#!/usr/bin/env python3
"""PreToolUse-Hook (Bash): blockt destruktive Kommandos via exit 2.

Historie:
- 2026-07-07 (p-275916a5eb): Inline-Bash-Blocker aus settings.json ersetzt
  (der las $CLAUDE_TOOL_INPUT_command — kein Teil des Hook-Interfaces → No-Op).
- 2026-07-21 (Fixsweep, Audit-Finding H-3 / verdicts_merged.json
  'destructive_command_blocker laesst kanonische Katastrophen-Formen durch'):
  Komplett-Haertung. Vorher ALLOWED: `rm -rf /*`, `rm -rf ~/*`,
  `git push origin +main`, `find / -delete`. Neu:
  * Token-basierte Analyse statt blankem Substring-Regex (shlex, quote-aware
    Segment-Split auf ; | & \n) — Kommando-Position zaehlt, nicht Substring.
  * rm: -r/-R/--recursive UND -f/--force in beliebiger Reihenfolge/Cluster
    auf /, /*, ~, ~/*, $HOME, $HOME/*, expandiertem Home-Pfad, . / .. → deny.
  * find … -delete ausserhalb /tmp bzw. nicht-rein-relativer Pfade → deny.
  * git push: +<refspec> (Force via Refspec-Plus) sowie --force/-f — beides
    nur erlaubt mit --force-with-lease → sonst deny.
  * git reset --hard: NUR Warnung (systemMessage, kein Block) — zu viele
    legitime Faelle.
  * Shell-Wrapper (bash/sh/zsh/… -c "…", eval …) und Command-Substitution
    ($(…), `…`) werden rekursiv analysiert.
- 2026-11-29 (Wochenpruefung SETUP_PRUEFUNG_2026-11-29 F1/F2/F4):
  * F1: Shell-Schluesselwoerter (if/then/elif/else/while/until/do/!/{/}/
    coproc, function NAME) an Kommando-Position werden uebersprungen;
    split_segments trennt zusaetzlich an ( ) — Subshells, case-Muster und
    Prozess-Substitution <(…) werden so als eigene Segmente geprueft.
  * F2: Wrapper-Optionen mit Wert werden getopt-genau uebersprungen
    (WRAPPER_OPTS: sudo -u/-g/-C/…, nice -n, timeout -s/-k + Dauer,
    ionice -c/-n, stdbuf -i/-o/-e, env -u/-C, env -S wird aufgespalten,
    xargs, exec, setsid, taskset/chrt + Positionsargument, busybox, pkexec).
    sudo -h nimmt laut sudo-Optstring (h::) nur einen angehaengten Wert.
  * F4: rekursives rm (auch ohne -f — ohne TTY fragt rm nicht nach) auf
    Systemwurzeln (/etc, /usr, /home, /home/<user>, …) und zentrale
    Home-Ordner (~/.claude, ~/projects, ~/wissen, ~/n8n_stack,
    ~/mcp-memory, ~/.ssh), inkl. /, /* und Glob-Formen → deny.
    Unterpfade (~/projects/x/build, /tmp/…) bleiben frei.
    rm --rec/--recur… (getopt-Praefixe) zaehlen als --recursive.

Quote-Literal-Tradeoff (dokumentiert, bewusst):
  Die Token-Analyse prueft nur die Kommando-Position. Reine Daten-Strings wie
  `echo "rm -rf /"` oder ein Commit-Message-Text blocken NICHT mehr (das war
  die False-Positive-Klasse aus dem Audit: Testscript geblockt, weil
  'git push --force' als Datenstring vorkam). Der Preis: destruktiver Code in
  Interpreter-One-Linern (`python -c "os.system('rm -rf /')"`) und via
  xargs-Stdin (`… | xargs rm -rf`) wird NICHT erkannt — diese Klassen deckt
  das safety-net-Plugin mit echtem Parser ab (aktiv, belegt 2026-11-29:
  blockte Bash-Aufrufe mit „rm -rf“ in Interpreter-Code und Heredoc-Text).
  Bekannter Fehlalarm seit F1 (2026-11-29): Heredoc-Textzeilen mit
  „(rm -rf ~)“ werden wie Befehle geprueft (Zeilen ohne Klammer schon vorher).
  bash -c "…" / eval / $(…) werden dagegen bewusst rekursiv mitgeprueft,
  weil deren String-Inhalt ausgefuehrt wird.

Best-effort: unerwarteter Fehler → exit 0 (Hook darf Session nie brechen).
Bei nicht-parsebaren Segmenten (shlex-Fehler) greift ein konservativer
Regex-Fallback statt fail-open.
Block: Meldung auf stderr + exit 2. Warnung: systemMessage-JSON + exit 0.
"""
import fnmatch
import json
import os
import posixpath
import re
import shlex
import sys

MAX_DEPTH = 6

HOME = os.path.expanduser("~")

# Wrapper, die vor dem eigentlichen Kommando stehen koennen:
# Name -> (Kurzoptionen mit Wert, Langoptionen mit Wert,
#          Pflicht-Positionsargumente vor dem Befehl).
# Kurzoptionen getopt-genau: Wert angehaengt (-uroot) oder im Folge-Token.
# sudo-Optstring 1.9.9: "+Aa:BbC:c:D:Eeg:Hh::iKklnPp:R:r:SsT:t:U:u:Vv"
# (h:: = Wert nur angehaengt, daher -h NICHT in der Liste).
WRAPPER_OPTS = {
    "sudo": ("aCcDgpRrTtUu",
             {"--auth-type", "--close-from", "--login-class", "--chdir",
              "--group", "--host", "--prompt", "--chroot", "--role", "--type",
              "--command-timeout", "--other-user", "--user"}, 0),
    "doas": ("aCu", set(), 0),
    "pkexec": ("", {"--user"}, 0),
    "command": ("", set(), 0),
    "exec": ("a", set(), 0),
    "nohup": ("", set(), 0),
    "setsid": ("", set(), 0),
    "busybox": ("", set(), 0),
    "time": ("fo", {"--format", "--output"}, 0),
    "nice": ("n", {"--adjustment"}, 0),
    "ionice": ("cnpPu", {"--class", "--classdata", "--pid", "--pgid",
                         "--uid"}, 0),
    "stdbuf": ("ioe", {"--input", "--output", "--error"}, 0),
    "env": ("uCS", {"--unset", "--chdir", "--split-string"}, 0),
    "timeout": ("sk", {"--signal", "--kill-after"}, 1),      # + DAUER
    "taskset": ("", set(), 1),                                # + MASKE
    "chrt": ("TPD", {"--sched-runtime", "--sched-period",
                     "--sched-deadline"}, 1),                 # + PRIORITAET
    "xargs": ("adEILnPs", {"--arg-file", "--delimiter", "--max-args",
                           "--max-procs", "--max-chars",
                           "--process-slot-var"}, 0),
}
WRAPPERS = set(WRAPPER_OPTS)
# Shell-Schluesselwoerter, nach denen an Kommando-Position ein Befehl folgt.
SHELL_KEYWORDS = {"if", "then", "elif", "else", "while", "until", "do",
                  "!", "{", "}", "coproc"}
# Shells, deren -c-Argument als Kommando-Text rekursiv analysiert wird.
SHELLS_WITH_C = {"bash", "sh", "zsh", "dash", "ksh", "ash", "busybox"}

_ASSIGN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*=.*")


def cmd_name(token):
    base = os.path.basename(token.strip())
    if base.lower().endswith(".exe"):
        base = base[:-4]
    return base


def _env_split(tokens, i, value):
    """env -S STRING: STRING wird in Argumente zerlegt und an Position i
    eingefuegt (GNU env)."""
    try:
        parts = shlex.split(value)
    except ValueError:
        parts = value.split()
    tokens[i:i] = parts


def skip_wrappers(tokens):
    """Entfernt fuehrende VAR=…-Assignments, Shell-Schluesselwoerter und
    Wrapper (sudo, env, timeout …) samt ihrer Optionen und Optionswerte."""
    tokens = list(tokens)
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if _ASSIGN.fullmatch(t) or t in SHELL_KEYWORDS:
            i += 1
            continue
        if t == "function":          # function NAME { …; }
            i += 2
            continue
        name = cmd_name(t)
        spec = WRAPPER_OPTS.get(name)
        if spec is None:
            break
        short_val, long_val, n_pos = spec
        i += 1
        while i < len(tokens):
            o = tokens[i]
            if o == "--":
                i += 1
                break
            if o == "-" and name == "env":   # env - == env -i
                i += 1
                continue
            if o.startswith("--"):
                key, eq, val = o.partition("=")
                i += 1
                if key in long_val and not eq:
                    val = tokens[i] if i < len(tokens) else ""
                    i += 1
                if name == "env" and key == "--split-string" and val:
                    _env_split(tokens, i, val)
                continue
            if o.startswith("-") and len(o) > 1:
                i += 1
                for k, ch in enumerate(o[1:], start=2):
                    if ch in short_val:
                        val = o[k:]
                        if not val:
                            val = tokens[i] if i < len(tokens) else ""
                            i += 1
                        if name == "env" and ch == "S" and val:
                            _env_split(tokens, i, val)
                        break
                continue
            break
        i += n_pos   # timeout DAUER, taskset MASKE, chrt PRIORITAET
    return tokens[i:]


def is_danger_rm_target(t):
    """Root/Home/CWD-Formen inkl. Wildcard-Varianten (/* , ~/* , $HOME/*)."""
    if not t:
        return False
    # /  //  /*  /*/ …
    if re.fullmatch(r"/+\**/*", t):
        return True
    # ~  ~/  ~/*
    if re.fullmatch(r"~(/+\**)?/*", t):
        return True
    # $HOME  ${HOME}  $HOME/  $HOME/*
    if re.fullmatch(r"\$\{?HOME\}?(/+\**)?/*", t, re.IGNORECASE):
        return True
    # .  ..  ./  ../  (CWD/Parent — wie im Original-Blocker)
    if re.fullmatch(r"\.\.?/?", t):
        return True
    # expandierter Home-Pfad (/home/<user>, /home/<user>/*)
    if HOME and HOME != "/":
        base = t
        if base.endswith("/*"):
            base = base[:-2]
        try:
            if base and os.path.normpath(base) == os.path.normpath(HOME):
                return True
        except Exception:
            pass
    return False


# F4 (2026-11-29): Systemwurzeln der ersten Ebene und zentrale Home-Ordner.
SYSTEM_ROOTS = {"bin", "boot", "dev", "etc", "home", "lib", "lib32", "lib64",
                "libx32", "opt", "proc", "root", "run", "sbin", "snap", "srv",
                "sys", "usr", "var"}
HOME_PROTECTED = {".claude", "projects", "wissen", "n8n_stack", "mcp-memory",
                  ".ssh"}
# Windows/Git-Bash (Hook synct auf den PC): /c, /c/Users, /c/Users/<user> …
WIN_ROOTS = {"users", "windows", "program files", "program files (x86)",
             "programdata"}


def _to_posix(p):
    """C:\\x bzw. C:/x -> /c/x (Git-Bash-Form); sonst unveraendert."""
    m = re.match(r"([A-Za-z]):[\\/]", p)
    if m:
        return "/" + m.group(1).lower() + "/" + p[3:].replace("\\", "/")
    return p


HOME_POSIX = _to_posix(HOME)
HOME_COMPS = [c for c in HOME_POSIX.split("/") if c] \
    if HOME_POSIX.startswith("/") else []


def _wild_only(comp):
    """Komponente, die nur aus Glob-Zeichen besteht (*, **, .*, ?)."""
    return bool(re.fullmatch(r"[*?.]+", comp)) and bool(re.search(r"[*?]", comp))


def is_protected_path(t):
    """F4: rekursives rm auf Systemwurzel (/etc, /usr/*, /home/<user> …) oder
    zentralen Home-Ordner (~/.claude, $HOME/projects/ …). Unterpfade darunter
    (~/projects/x/build, /tmp/…) sind NICHT geschuetzt."""
    if not t:
        return False
    p = _to_posix(t)
    m = re.match(r"(~|\$\{?HOME\}?)(?=/|$)", p, re.IGNORECASE)
    if m and HOME_COMPS:
        p = HOME_POSIX + p[m.end():]
    elif p.startswith("~"):              # ~root, ~botuser/x
        try:
            p = _to_posix(os.path.expanduser(p))
        except Exception:
            pass
    if not p.startswith("/"):
        # relativ: nur reine Eltern-Ketten (../.., ../../..)
        try:
            norm = posixpath.normpath(p)
        except Exception:
            return False
        return all(c == ".." for c in norm.split("/")) and norm.count("..") > 1
    comps = [c for c in posixpath.normpath("/" + p.lstrip("/")).split("/") if c]
    while comps and _wild_only(comps[-1]):
        comps.pop()
    if not comps:
        return False                     # / bzw. /* → is_danger_rm_target
    first = comps[0]
    if len(comps) == 1:
        return (any(fnmatch.fnmatchcase(r, first) for r in SYSTEM_ROOTS)
                or bool(re.fullmatch(r"[A-Za-z]", first)))   # Laufwerk /c
    if len(comps) == 2 and fnmatch.fnmatchcase("home", first):
        return True                      # /home/<user>, /home/*
    if re.fullmatch(r"[A-Za-z]", first):
        if len(comps) == 2 and comps[1].lower() in WIN_ROOTS:
            return True                  # /c/Users, /c/Windows …
        if len(comps) == 3 and comps[1].lower() == "users":
            return True                  # /c/Users/<user>
    if (HOME_COMPS and len(comps) == len(HOME_COMPS) + 1 and
            all(fnmatch.fnmatchcase(h, c) for h, c in zip(HOME_COMPS, comps))):
        return any(fnmatch.fnmatchcase(n, comps[-1]) for n in HOME_PROTECTED)
    return False


def check_rm(tokens):
    recursive = force = False
    targets = []
    after_ddash = False
    for t in tokens[1:]:
        if not after_ddash:
            if t == "--":
                after_ddash = True
                continue
            if t.startswith("--"):
                # getopt_long akzeptiert eindeutige Praefixe (--rec, --forc)
                if len(t) >= 3 and "--recursive".startswith(t):
                    recursive = True
                elif len(t) >= 3 and "--force".startswith(t):
                    force = True
                continue
            if t.startswith("-") and len(t) > 1:
                flags = t[1:]
                if "r" in flags or "R" in flags:
                    recursive = True
                if "f" in flags:
                    force = True
                continue
        targets.append(t)
    # Rekursiv genuegt: ohne TTY fragt rm auch ohne -f nicht nach.
    if recursive:
        for t in targets:
            if is_danger_rm_target(t):
                return f"rm -rf auf gefaehrlichem Ziel '{t}' (Root/Home/CWD)"
            if is_protected_path(t):
                return (f"rm -r auf geschuetztem Pfad '{t}' "
                        f"(Systemwurzel/zentraler Home-Ordner)")
    return None


def is_danger_find_path(p):
    """Erlaubt: /tmp(/…) und rein relative Pfade in cwd. Alles andere: Gefahr."""
    if p.startswith("~") or p.startswith("$"):
        return True
    if p.startswith("/"):
        try:
            norm = os.path.normpath(p)
        except Exception:
            return True
        return not (norm == "/tmp" or norm.startswith("/tmp/"))
    # relativ: nur gefaehrlich, wenn es nach oben ausbricht
    try:
        norm = os.path.normpath(p)
    except Exception:
        return True
    return norm == ".." or norm.startswith("../")


def check_find(tokens):
    if "-delete" not in tokens:
        return None
    paths = []
    for t in tokens[1:]:
        if t in ("-H", "-L", "-P", "-O0", "-O1", "-O2", "-O3"):
            continue
        if t in ("(", "!"):
            break
        if t.startswith("-") and len(t) > 1:
            break
        paths.append(t)
    if not paths:
        paths = ["."]  # GNU-find-Default: cwd → rein relativ → ok
    for p in paths:
        if is_danger_find_path(p):
            return (f"find -delete auf '{p}' (nur /tmp oder rein relative "
                    f"Pfade in cwd erlaubt)")
    return None


def check_git(tokens):
    """Returns (block_msg | None, warn_msg | None)."""
    # git-Global-Optionen vor dem Subcommand ueberspringen
    i = 1
    while i < len(tokens):
        t = tokens[i]
        if t in ("-C", "-c", "--git-dir", "--work-tree", "--namespace",
                 "--exec-path"):
            i += 2
            continue
        if t.startswith("-"):
            i += 1
            continue
        break
    if i >= len(tokens):
        return None, None
    sub = tokens[i]
    rest = tokens[i + 1:]

    if sub == "push":
        has_lease = any(a == "--force-with-lease" or
                        a.startswith("--force-with-lease=") for a in rest)
        has_force = any(
            a == "--force" or
            (a.startswith("-") and not a.startswith("--") and "f" in a[1:])
            for a in rest)
        plus_refspec = any(
            not a.startswith("-") and re.fullmatch(r"\+\S+", a)
            for a in rest)
        if not has_lease:
            if plus_refspec:
                return ("git push mit +<refspec> (Force-Push via Refspec-Plus)"
                        " — nutze --force-with-lease", None)
            if has_force:
                return ("git push --force/-f ohne --force-with-lease", None)
        return None, None

    if sub == "reset" and "--hard" in rest:
        # NUR WARNEN: zu viele legitime Faelle (frischer Clone, CI, Recovery).
        return None, ("git reset --hard verwirft alle uncommitteten "
                      "Aenderungen unwiederbringlich — vorher 'git stash' "
                      "oder 'git status' pruefen.")

    return None, None


def check_misc(tokens):
    """Windows-/Disk-Destruktiv-Klassiker aus der Original-Liste,
    jetzt token-basiert (Kommando-Position statt Substring)."""
    name = cmd_name(tokens[0]).lower()
    rest = [t.lower() for t in tokens[1:]]
    if name == "del" and any(t in ("/s", "/q") for t in rest):
        return "del /s|/q"
    if name == "rmdir" and "/s" in rest:
        return "rmdir /s"
    if name == "format" and any(re.fullmatch(r"[a-z]:", t) for t in rest):
        return "format <Laufwerk>"
    if name.startswith("mkfs"):
        return "mkfs"
    if name == "dd" and any(t.startswith("if=") for t in tokens[1:]):
        return "dd if="
    return None


# ---------------------------------------------------------------------------
# Segmentierung + Rekursion
# ---------------------------------------------------------------------------

def split_segments(text):
    """Quote-aware Split auf ; & | ( ) und Newlines (ausserhalb von Quotes).
    ( ) seit 2026-11-29 (F1): Subshell, case-Muster, <(…) als eigene
    Segmente; escapte \\( \\) (find-Ausdruecke) bleiben stehen."""
    segments = []
    cur = []
    q = None  # aktives Quote-Zeichen oder None
    escape = False
    for ch in text:
        if escape:
            cur.append(ch)
            escape = False
            continue
        if ch == "\\" and q != "'":
            cur.append(ch)
            escape = True
            continue
        if q:
            cur.append(ch)
            if ch == q:
                q = None
            continue
        if ch in ("'", '"'):
            q = ch
            cur.append(ch)
            continue
        if ch in (";", "&", "|", "\n", "(", ")"):
            seg = "".join(cur).strip()
            if seg:
                segments.append(seg)
            cur = []
            continue
        cur.append(ch)
    seg = "".join(cur).strip()
    if seg:
        segments.append(seg)
    return segments


def extract_substitutions(text):
    """Innere Kommandos aus $(…) und `…` herausziehen (werden ausgefuehrt,
    auch innerhalb von Double-Quotes). Gibt (rest_text, [inner, …]) zurueck."""
    inners = []
    # innermost-first, iterativ
    for _ in range(10):
        m = re.search(r"\$\(([^()]*)\)", text)
        if not m:
            break
        inners.append(m.group(1))
        text = text[:m.start()] + " __SUBST__ " + text[m.end():]
    for _ in range(10):
        m = re.search(r"`([^`]*)`", text)
        if not m:
            break
        inners.append(m.group(1))
        text = text[:m.start()] + " __SUBST__ " + text[m.end():]
    return text, inners


# Konservativer Regex-Fallback fuer Segmente, die shlex nicht parsen kann
# (z.B. unbalancierte Quotes). Bewusst grob — lieber ein False-Positive als
# fail-open auf einem nicht-analysierbaren Segment.
_FB_TARGET = r"(/+\*?|~(/+\*?)?|\$\{?home\}?(/+\*?)?|\.\.?/?)(\s|$|[;&|)])"
FALLBACK_PATTERNS = [
    (r"(^|[;&|(\s])rm\s+-[a-z-]*r[a-z-]*f[a-z-]*\s+(--\s+)?" + _FB_TARGET,
     "rm -rf auf Root/Home/CWD"),
    (r"(^|[;&|(\s])rm\s+-[a-z-]*f[a-z-]*r[a-z-]*\s+(--\s+)?" + _FB_TARGET,
     "rm -fr auf Root/Home/CWD"),
    (r"(^|[;&|(\s])find\s+(/(?!tmp(/|\s|$))|~|\$home|\.\.)\S*[^\n]*\s-delete(\s|$)",
     "find -delete ausserhalb /tmp"),
    (r"(^|[;&|(\s])git\s+push\s+(?!.*--force-with-lease)"
     r"(.*\s--force(\s|$)|.*\s-[a-z]*f[a-z]*(\s|$)|.*\s\+\S+)",
     "git push --force / +refspec (nutze --force-with-lease)"),
    (r"(^|[;&|(\s])del\s+/[sq]\b", "del /s|/q"),
    (r"(^|[;&|(\s])rmdir\s+/s\b", "rmdir /s"),
    (r"(^|[;&|(\s])format\s+[a-z]:", "format <Laufwerk>"),
    (r"(^|[;&|(\s])mkfs", "mkfs"),
    (r"(^|[;&|(\s])dd\s+if=", "dd if="),
]


def fallback_scan(segment):
    low = segment.lower()
    for pat, name in FALLBACK_PATTERNS:
        try:
            if re.search(pat, low):
                return name
        except Exception:
            continue
    return None


def analyze_text(text, depth, blocks, warns):
    if depth > MAX_DEPTH or not text.strip():
        return
    text, inners = extract_substitutions(text)
    for inner in inners:
        analyze_text(inner, depth + 1, blocks, warns)
    for segment in split_segments(text):
        analyze_segment(segment, depth, blocks, warns)


def analyze_segment(segment, depth, blocks, warns):
    try:
        tokens = shlex.split(segment)
    except ValueError:
        hit = fallback_scan(segment)
        if hit:
            blocks.append(hit)
        return
    if not tokens:
        return
    tokens = skip_wrappers(tokens)
    if not tokens:
        return
    name = cmd_name(tokens[0])

    # Shell-Wrapper: Inhalt von -c wird ausgefuehrt → rekursiv analysieren.
    # Auch Cluster wie -ec / -xc zaehlen (letztes c = command-string).
    if name in SHELLS_WITH_C:
        for j, t in enumerate(tokens):
            if j == 0:
                continue
            is_c = (t == "-c" or
                    (t.startswith("-") and not t.startswith("--")
                     and "c" in t[1:]))
            if is_c and j + 1 < len(tokens):
                analyze_text(tokens[j + 1], depth + 1, blocks, warns)
                break
        return
    if name == "eval":
        analyze_text(" ".join(tokens[1:]), depth + 1, blocks, warns)
        return

    if name == "rm":
        hit = check_rm(tokens)
        if hit:
            blocks.append(hit)
        return
    if name == "find":
        hit = check_find(tokens)
        if hit:
            blocks.append(hit)
        return
    if name == "git":
        block, warn = check_git(tokens)
        if block:
            blocks.append(block)
        if warn:
            warns.append(warn)
        return
    hit = check_misc(tokens)
    if hit:
        blocks.append(hit)


def main():
    try:
        data = json.load(sys.stdin)
        cmd = ((data.get("tool_input") or {}).get("command", "") or "")
    except Exception:
        sys.exit(0)
    if not cmd.strip():
        sys.exit(0)

    blocks, warns = [], []
    try:
        analyze_text(cmd, 0, blocks, warns)
    except Exception:
        # Best-effort: Analyzer-Bug darf die Session nicht brechen —
        # letzter Rettungsanker: Fallback-Regex auf dem Roh-Kommando.
        try:
            hit = fallback_scan(cmd)
            if hit:
                blocks.append(hit)
        except Exception:
            sys.exit(0)

    if blocks:
        print(f"BLOCKED destructive ({blocks[0]}): {cmd[:200]}",
              file=sys.stderr)
        sys.exit(2)
    if warns:
        try:
            print(json.dumps({
                "systemMessage": "destructive_command_blocker WARNUNG: "
                                 + " | ".join(dict.fromkeys(warns))
            }))
        except Exception:
            pass
        sys.exit(0)
    sys.exit(0)


if __name__ == "__main__":
    main()

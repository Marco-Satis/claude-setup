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
- 2026-11-29 (Folgeauftrag Setup Server, Befund Setup PC):
  * Windows: powershell/pwsh -Command/-c/-CommandWithArgs (Remove-Item,
    ri, rm, del, erase, rd, rmdir mit -Recurse, auch 'gci <ziel> |
    Remove-Item -Recurse') und cmd /c|/k (rmdir/rd /s, del/erase /s) auf
    geschuetzte Ziele → deny. -EncodedCommand wird dekodiert; rekursives
    Loeschen darin → deny unabhaengig vom Ziel. /c/Users/<user>/.claude …
    ist unabhaengig vom HOME der Maschine geschuetzt.
  * F13: find … -exec/-execdir/-ok/-okdir rm wird wie -delete geprueft.
  * Heredoc-Fehlalarm: Koerper von 'cat > x.md <<W' / 'tee x.md <<W'
    (Dokument-Endung, einziger Befehl der Zeile) wird nicht mehr als
    Befehl gelesen; alle anderen Heredocs weiter Zeile fuer Zeile.
- 2026-11-29 (dritter Auftrag, Befund Setup PC 08:50):
  * stdin/stdout/stderr auf UTF-8 (Windows-cp1252: Dekodierfehler = fail-open).
  * is_danger_find_path mit posixpath (ntpath machte /tmp/x zu \\tmp\\x).
  * PowerShell-Modus: tool_name PowerShell bzw. mcp__terminal__run_in_terminal
    → Befehlstext direkt an analyze_ps_text. Dort zusaetzlich rm in GNU-Form
    (-rf), bash -c '…' und git (Force-Push).

Quote-Literal-Tradeoff (dokumentiert, bewusst):
  Die Token-Analyse prueft nur die Kommando-Position. Reine Daten-Strings wie
  `echo "rm -rf /"` oder ein Commit-Message-Text blocken NICHT mehr (das war
  die False-Positive-Klasse aus dem Audit: Testscript geblockt, weil
  'git push --force' als Datenstring vorkam). Der Preis: destruktiver Code in
  Interpreter-One-Linern (`python -c "os.system('rm -rf /')"`) und via
  xargs-Stdin (`… | xargs rm -rf`) wird NICHT erkannt — diese Klassen deckt
  das safety-net-Plugin mit echtem Parser ab (aktiv, belegt 2026-11-29:
  blockte Bash-Aufrufe mit „rm -rf“ in Interpreter-Code und Heredoc-Text).
  Heredoc-Textzeilen werden wie Befehle geprueft, ausser bei Dokument-
  Heredocs (strip_doc_heredocs, siehe Historie 2026-11-29).
  bash -c "…" / eval / $(…) werden dagegen bewusst rekursiv mitgeprueft,
  weil deren String-Inhalt ausgefuehrt wird.

Best-effort: unerwarteter Fehler → exit 0 (Hook darf Session nie brechen).
Bei nicht-parsebaren Segmenten (shlex-Fehler) greift ein konservativer
Regex-Fallback statt fail-open.
Block: Meldung auf stderr + exit 2. Warnung: systemMessage-JSON + exit 0.
"""
import base64
import binascii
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
        if len(comps) == 4 and comps[1].lower() == "users":
            # /c/Users/<user>/.claude … — unabhaengig vom HOME der Maschine
            return any(fnmatch.fnmatchcase(n, comps[3].lower())
                       for n in HOME_PROTECTED)
    if (HOME_COMPS and len(comps) == len(HOME_COMPS) + 1 and
            all(fnmatch.fnmatchcase(h, c) for h, c in zip(HOME_COMPS, comps))):
        return any(fnmatch.fnmatchcase(n, comps[-1]) for n in HOME_PROTECTED)
    return False


def _expand_home(t):
    """~ / $HOME am Anfang -> HOME_POSIX; C:\\x -> /c/x."""
    m = re.match(r"(~|\$\{?HOME\}?)(?=/|$)", t, re.IGNORECASE)
    if m and HOME_COMPS:
        return HOME_POSIX + t[m.end():]
    return _to_posix(t)


def _cd_target(tokens, cwd):
    """T-03 (02.12.2026): Verzeichnis nach 'cd …'; None = unbekannt."""
    args = [t for t in tokens[1:] if not (t.startswith("-") and t != "-")]
    t = _expand_home(args[0]) if args else HOME_POSIX
    if not t or t == "-" or "$" in t or "`" in t:
        return None
    if not t.startswith("/"):
        if not cwd:
            return None
        t = posixpath.join(cwd, t)
    return posixpath.normpath(t)


def _abs(t, cwd):
    """Relatives Ziel gegen das per cd bekannte Verzeichnis aufloesen."""
    if not cwd or not t or t.startswith(("/", "~", "$")) or re.match(r"[A-Za-z]:", t):
        return None
    return posixpath.normpath(posixpath.join(cwd, t))


def check_rm(tokens, cwd=None):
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
        # T-03: relative Ziele zusaetzlich gegen das per cd bekannte Verzeichnis
        cands = targets + [r for r in (_abs(x, cwd) for x in targets) if r]
        for t in cands:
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
    # posixpath statt os.path: unter Windows machte ntpath aus /tmp/x „\tmp\x“
    # und aus ../.. „..\..“ (beides falsch bewertet; Befund Setup PC 29.11.)
    if p.startswith("/"):
        try:
            norm = posixpath.normpath(p)
        except Exception:
            return True
        return not (norm == "/tmp" or norm.startswith("/tmp/"))
    # relativ: nur gefaehrlich, wenn es nach oben ausbricht
    try:
        norm = posixpath.normpath(p)
    except Exception:
        return True
    return norm == ".." or norm.startswith("../")


def _find_exec_rm(tokens):
    """F13: -exec/-execdir/-ok/-okdir mit rm (auch hinter sudo, /bin/rm)."""
    for idx, t in enumerate(tokens):
        if t in ("-exec", "-execdir", "-ok", "-okdir"):
            sub = skip_wrappers(tokens[idx + 1:])
            if sub and cmd_name(sub[0]) == "rm":
                return True
    return False


def check_find(tokens, cwd=None):
    has_delete = "-delete" in tokens
    if not has_delete and not _find_exec_rm(tokens):
        return None
    action = "-delete" if has_delete else "-exec rm"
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
            return (f"find {action} auf '{p}' (nur /tmp oder rein relative "
                    f"Pfade in cwd erlaubt)")
        r = _abs(p, cwd)
        if r and (is_danger_rm_target(r) or is_protected_path(r)):
            return (f"find {action} auf '{p}' = '{r}' (nach cd: Home, "
                    f"Systemwurzel oder geschuetzter Ordner)")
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
    # T-05 (02.12.2026): lokale Gegenstuecke zu ssh_netcup_guard DENY_PATTERNS
    if name == "crontab" and any(re.fullmatch(r"-[a-z]*r[a-z]*", t)
                                 for t in rest):
        return "crontab -r (loescht die komplette crontab)"
    if name in ("chmod", "chown", "chgrp") and any(
            t == "--recursive" or re.fullmatch(r"-[A-Za-z]*R[A-Za-z]*", t)
            for t in tokens[1:]):
        for t in tokens[1:]:
            if t.startswith("-") or re.fullmatch(r"\.\.?/?", t):
                continue
            if is_danger_rm_target(t) or (re.fullmatch(r"/+[^/]+/*", t)
                                          and is_protected_path(t)):
                return f"{name} -R auf Root/Home/Systemwurzel '{t}'"
    if name in ("shutdown", "poweroff", "reboot", "halt") or (
            name == "systemctl" and any(t in ("poweroff", "reboot", "halt")
                                        for t in rest)):
        return f"{name} (Herunterfahren/Neustart)"
    if name == "ufw" and any(t in ("disable", "reset") for t in rest):
        return "ufw disable/reset"
    if name in ("iptables", "ip6tables") and any(
            t in ("-F", "--flush") for t in tokens[1:]):
        return "iptables -F (Firewall-Regeln leeren)"
    return None


# ---------------------------------------------------------------------------
# Windows: PowerShell und cmd (2026-11-29, Befund Setup PC)
# Gleiche Zielpruefung wie bei rm (is_danger_rm_target/is_protected_path);
# Windows-Pfade (\, Laufwerk, %USERPROFILE%, $env:USERPROFILE) werden vorher
# umgeformt.
# ---------------------------------------------------------------------------

PS_DELETE = {"remove-item", "ri", "rm", "del", "erase", "rd", "rmdir"}
PS_LIST = {"get-childitem", "gci", "ls", "dir", "get-item", "gi"}
_PS_VALUE_FULL = ("psconsolefile", "version", "inputformat", "outputformat",
                  "windowstyle", "configurationname", "executionpolicy",
                  "workingdirectory", "settingsfile", "custompipename",
                  "configurationfile", "encodedarguments")
_PS_VALUE_ALIAS = {"v", "o", "of", "if", "inp", "w", "wd", "ep", "ex",
                   "config", "settings", "ea"}
_PS_DEL_RE = re.compile(
    r"(?i)(?<![\w-])(remove-item|ri|rm|del|erase|rd|rmdir)(?![\w-])")
_PS_REC_RE = re.compile(
    r"(?i)(?<![\w-])-r(?:e(?:c(?:u(?:r(?:s(?:e)?)?)?)?)?)?(?![\w-])")


def _rejoin(tokens):
    """Argumente wieder zu Befehlstext: ein einzelnes Argument ist der Text
    selbst; sonst Argumente mit Leerraum quoten ("C:\\Program Files")."""
    if len(tokens) == 1:
        return tokens[0]
    return " ".join((f"'{t}'" if '"' in t else f'"{t}"')
                    if re.search(r"\s", t) else t for t in tokens)


def _win_cmd_name(token):
    base = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return base[:-4] if base.endswith(".exe") else base


def _win_danger(targets):
    """Erstes geschuetztes Ziel (Windows-Schreibweise erlaubt) oder None."""
    for t in targets:
        t = t.strip()
        if not t:
            continue
        w = re.sub(r"(?i)^(%USERPROFILE%|%HOMEDRIVE%%HOMEPATH%|"
                   r"\$\{?(?:env:)?(?:USERPROFILE|HOME)\}?)", "~", t)
        w = w.replace("\\", "/")
        if is_danger_rm_target(w) or is_protected_path(w):
            return t
    return None


def ps_statements(text):
    """PowerShell-Text grob in Anweisungen zerlegen -> [(tokens, trenner)].
    Quotes ' und " (Backtick-Escape, ''/"" als Literal), Kommentare #,
    Trenner ; | & ( ) { } und Zeilenende."""
    stmts, cur, tok = [], [], []
    sep = None
    q = None
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if q:
            if ch == "`" and q == '"' and i + 1 < n:
                tok.append(text[i + 1])
                i += 2
                continue
            if ch == q:
                if i + 1 < n and text[i + 1] == q:
                    tok.append(q)
                    i += 2
                    continue
                q = None
            else:
                tok.append(ch)
            i += 1
            continue
        if ch == "`" and i + 1 < n:
            if text[i + 1] in "\r\n":        # Zeilenfortsetzung
                if tok:
                    cur.append("".join(tok))
                    tok = []
            else:
                tok.append(text[i + 1])
            i += 2
            continue
        if ch in "'\"":
            q = ch
            i += 1
            continue
        if ch == "#" and not tok:
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if ch in " \t":
            if tok:
                cur.append("".join(tok))
                tok = []
            i += 1
            continue
        if ch in ";|&(){}\r\n":
            if tok:
                cur.append("".join(tok))
                tok = []
            if cur:
                stmts.append((cur, sep))
                cur = []
                sep = ch
            elif ch not in "({":             # 'a | (b)': Pipe merken
                sep = ch
            i += 1
            continue
        tok.append(ch)
        i += 1
    if tok:
        cur.append("".join(tok))
    if cur:
        stmts.append((cur, sep))
    return stmts


def _ps_remove_args(stmt):
    """Remove-Item/Get-ChildItem-Aufruf -> (rekursiv, [ziele], whatif).
    Parameternamen wie in PowerShell als eindeutige Praefixe."""
    recursive = whatif = False
    targets = []
    i = 1
    while i < len(stmt):
        t = stmt[i]
        if t.startswith("-") and len(t) > 1 and not t[1].isdigit():
            key, colon, val = t[1:].partition(":")
            k = key.lower()
            off = val.lower() in ("$false", "0")
            if k and "recurse".startswith(k):
                recursive = not off
            elif len(k) >= 2 and "whatif".startswith(k):
                whatif = not off
            elif (k in ("lp", "pspath") or (k and "path".startswith(k)) or
                  (len(k) >= 2 and "literalpath".startswith(k))):
                if colon:
                    targets.append(val)
                elif i + 1 < len(stmt):
                    i += 1
                    targets.append(stmt[i])
            elif len(k) >= 2 and any(f.startswith(k) for f in (
                    "filter", "include", "exclude", "credential", "stream",
                    "depth", "attributes")):
                if not colon:
                    i += 1
            i += 1
            continue
        targets.append(t)
        i += 1
    # 'a,b' = Array; cmd-artige Schalter (/s) sind in PowerShell keine Laufwerke
    out = [x for t in targets for x in t.split(",")
           if x.strip() and not re.fullmatch(r"/{1,2}[A-Za-z]", x.strip())]
    return recursive, out, whatif


def analyze_ps_text(text, depth, blocks, warns):
    """PowerShell-Befehlstext: Remove-Item & Co. mit -Recurse auf geschuetzte
    Ziele (auch 'Get-ChildItem <ziel> | Remove-Item -Recurse')."""
    if depth > MAX_DEPTH or not text.strip():
        return
    stmts = ps_statements(text)
    for idx, (stmt, sep) in enumerate(stmts):
        while stmt and stmt[0] in (".", "&"):
            stmt = stmt[1:]
        if not stmt:
            continue
        name = _win_cmd_name(stmt[0])
        if name in PS_DELETE:
            rec, targets, whatif = _ps_remove_args(stmt)
            if whatif:
                continue
            if name == "rm" and any(
                    t == "--recursive" or
                    re.fullmatch(r"-[fiIdv]*[rR][fiIrRdv]*", t)
                    for t in stmt[1:]):
                # GNU-Form (-rf, -fr, -Rf): in PowerShell ist rm ein Alias
                # von Remove-Item und -rf ein Bindungsfehler; rm.exe (Git)
                # oder pwsh ohne Alias loescht aber rekursiv → wie rm -r.
                rec = True
            if not targets and sep == "|" and idx > 0:
                prev = stmts[idx - 1][0]
                if prev and _win_cmd_name(prev[0]) in PS_LIST:
                    prev_rec, targets, _ = _ps_remove_args(prev)
                    rec = rec or prev_rec
            if rec:
                hit = _win_danger(targets)
                if hit:
                    blocks.append(f"powershell {stmt[0]} -Recurse auf "
                                  f"geschuetztem Ziel '{hit}'")
        elif name in ("invoke-expression", "iex"):   # PowerShell-eval
            args = stmt[1:]
            if args and re.fullmatch(r"(?i)-c(o(m(m(a(n(d)?)?)?)?)?)?", args[0]):
                args = args[1:]
            analyze_ps_text(_rejoin(args), depth + 1, blocks, warns)
        elif name in ("powershell", "pwsh"):
            check_powershell(stmt, depth, blocks, warns)
        elif name == "cmd":
            check_cmd(stmt, depth, blocks, warns)
        elif name in SHELLS_WITH_C:                    # bash -c '…' aus PS
            _shell_c(stmt, depth, blocks, warns)
        elif name == "git":                            # natives git: Force-Push
            block, warn = check_git(stmt)
            if block:
                blocks.append(block)
            if warn:
                warns.append(warn)


def _ps_encoded(value, depth, blocks, warns):
    """-EncodedCommand: Base64 UTF-16LE. Rekursives Loeschen darin → Block
    unabhaengig vom Ziel (Kodierung verschleiert den Befehl)."""
    try:
        raw = base64.b64decode(value + "=" * (-len(value) % 4))
        text = raw.decode("utf-16-le", errors="ignore")
    except (binascii.Error, ValueError):
        return
    if _PS_DEL_RE.search(text) and _PS_REC_RE.search(text):
        blocks.append("powershell -EncodedCommand mit rekursivem Loeschen "
                      "(Remove-Item/rm/del … -Recurse)")
        return
    analyze_ps_text(text, depth + 1, blocks, warns)


def check_powershell(tokens, depth, blocks, warns):
    """powershell/pwsh: -Command/-c (Rest = Befehl), -CommandWithArgs,
    -EncodedCommand/-enc/-e/-ec; -File ist nicht pruefbar."""
    i = 1
    while i < len(tokens):
        t = tokens[i]
        if t.startswith("-") and len(t) > 1:
            k = t.lstrip("-").split(":", 1)[0].lower()
            if k == "c" or (len(k) >= 3 and "command".startswith(k)):
                rest = tokens[i + 1:]
                if rest and rest != ["-"]:
                    analyze_ps_text(_rejoin(rest), depth + 1, blocks, warns)
                return
            if k == "cwa" or (len(k) >= 8 and "commandwithargs".startswith(k)):
                if i + 1 < len(tokens):
                    analyze_ps_text(tokens[i + 1], depth + 1, blocks, warns)
                return
            if k in ("e", "ec") or (len(k) >= 2 and
                                    "encodedcommand".startswith(k)):
                if i + 1 < len(tokens):
                    _ps_encoded(tokens[i + 1], depth, blocks, warns)
                return
            if k == "f" or (len(k) >= 2 and "file".startswith(k)):
                return
            if k in _PS_VALUE_ALIAS or (len(k) >= 3 and any(
                    f.startswith(k) for f in _PS_VALUE_FULL)):
                i += 2
                continue
            i += 1
            continue
        # Positionsargument: Windows PowerShell 5.1 nimmt den Rest als -Command
        analyze_ps_text(_rejoin(tokens[i:]), depth + 1, blocks, warns)
        return


def cmd_statements(text):
    """cmd-Text in Anweisungen zerlegen: Trenner & | ( ) Zeilenende,
    Quotes ", Escape ^, Argument-Trenner Leerraum , ; =."""
    stmts, cur, tok = [], [], []
    q = False
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            q = not q
            i += 1
            continue
        if not q and ch == "^" and i + 1 < n:
            tok.append(text[i + 1])
            i += 2
            continue
        if not q and ch in " \t,;=&|()\r\n":
            if tok:
                cur.append("".join(tok))
                tok = []
            if ch in "&|()\r\n" and cur:
                stmts.append(cur)
                cur = []
            i += 1
            continue
        tok.append(ch)
        i += 1
    if tok:
        cur.append("".join(tok))
    if cur:
        stmts.append(cur)
    return stmts


def analyze_cmd_text(text, depth, blocks, warns):
    """cmd-Befehlstext: rmdir/rd /s und del/erase /s auf geschuetzte Ziele."""
    if depth > MAX_DEPTH or not text.strip():
        return
    for stmt in cmd_statements(text):
        first = stmt[0].lstrip("@")
        m = re.fullmatch(r"(?i)(rmdir|rd|del|erase)((?:/[^/]*)+)", first)
        if m:                                  # rmdir/s/q x
            stmt = ([m.group(1)] + ["/" + f for f in m.group(2).split("/") if f]
                    + stmt[1:])
        else:
            stmt = [first] + stmt[1:]
        if not stmt[0]:
            continue
        name = _win_cmd_name(stmt[0])
        if name in ("rmdir", "rd", "del", "erase"):
            flag_re = (r"/{1,2}[sSqQ]" if name in ("rmdir", "rd") else
                       r"/{1,2}([pPfFsSqQ]|[aA](:\S*)?)")
            flags = [t for t in stmt[1:] if re.fullmatch(flag_re, t)]
            targets = [t for t in stmt[1:] if not re.fullmatch(flag_re, t)]
            if any(f.lstrip("/").lower() == "s" for f in flags):
                hit = _win_danger(targets)
                if hit:
                    blocks.append(f"cmd {name} /s auf geschuetztem Ziel "
                                  f"'{hit}'")
        elif name in ("powershell", "pwsh"):
            check_powershell(stmt, depth, blocks, warns)
        elif name == "cmd":
            check_cmd(stmt, depth, blocks, warns)


def check_cmd(tokens, depth, blocks, warns):
    """cmd /c|/k <befehl> (auch //c aus Git-Bash und angehaengt /crmdir)."""
    for i in range(1, len(tokens)):
        t = tokens[i]
        m = re.fullmatch(r"/{1,2}([cCkK])(.*)", t, re.S)
        if m:
            text = _rejoin(([m.group(2)] if m.group(2) else [])
                           + tokens[i + 1:])
            analyze_cmd_text(text, depth + 1, blocks, warns)
            return
        if not t.startswith("/"):
            return                             # ohne /c, /k: interaktiv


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
    comment = False  # T-01 (02.12.2026): '#' am Wortanfang bis Zeilenende = Kommentar
    for ch in text:
        if comment:
            if ch != "\n":
                continue
            comment = False          # das Newline trennt weiter das Segment
        if escape:
            if ch == "\n":
                cur.pop()            # T-08: Backslash+Newline = Zeilenfortsetzung
            else:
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
        if ch == "#" and (not cur or cur[-1] in " \t"):
            comment = True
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


# Heredoc-Text in eine Dokument-Datei ist kein Befehl (Fehlalarm seit F1).
# Bewusst eng: nur 'cat > x.md <<W' bzw. 'tee [-a] x.md <<W' als einziger
# Befehl der Zeile, Ziel mit Dokument-Endung, Begrenzer vorhanden. Alles
# andere (Shell/Interpreter, Pipe, Skriptdatei, stdout, kein Begrenzer)
# wird weiter Zeile fuer Zeile geprueft. $(…)/`…` im Koerper sind vorher
# von extract_substitutions herausgezogen und geprueft.
_HEREDOC_RE = re.compile(r"<<(-?)[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|"
                         r"\\?([A-Za-z_][A-Za-z_0-9]*))")
_DOC_EXT = re.compile(r"(?i)\.(md|txt|csv|json|html?|rst|xml|log)$")


def _heredoc_line_is_doc(line):
    segs = split_segments(line)
    if len(segs) != 1:
        return False
    try:
        tokens = skip_wrappers(shlex.split(segs[0]))
    except ValueError:
        return False
    if not tokens or cmd_name(tokens[0]) not in ("cat", "tee"):
        return False
    is_tee = cmd_name(tokens[0]) == "tee"
    targets = []
    i = 1
    while i < len(tokens):
        t = tokens[i]
        if t.startswith("<<"):
            i += 2 if t in ("<<", "<<-") else 1
            continue
        m = re.fullmatch(r"1?(>>?)(.*)", t)
        if m:
            if m.group(2).startswith("&"):
                return False
            if m.group(2):
                targets.append(m.group(2))
            elif i + 1 < len(tokens):
                i += 1
                targets.append(tokens[i])
            else:
                return False
            i += 1
            continue
        if re.fullmatch(r"2>>?.*", t):
            i += 2 if t in ("2>", "2>>") else 1
            continue
        if re.match(r"\d*[<>]", t):
            return False
        if not t.startswith("-"):
            if not is_tee:
                return False                   # cat liest weitere Dateien
            targets.append(t)
        i += 1
    return bool(targets) and all(_DOC_EXT.search(x) for x in targets)


def strip_doc_heredocs(text):
    """Koerper von Dokument-Heredocs entfernen (Startzeile und Begrenzer
    bleiben). Quote-aware: '<<' in Quotes ist kein Heredoc."""
    if "<<" not in text:
        return text
    out = []
    pos = line_start = 0
    pending = []
    q = None
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if q:
            if ch == "\\" and q == '"':
                i += 2
                continue
            if ch == q:
                q = None
            i += 1
            continue
        if ch == "\\":
            i += 2
            continue
        if ch in "'\"":
            q = ch
            i += 1
            continue
        if (ch == "<" and text.startswith("<<", i)
                and not text.startswith("<<<", i)
                and (i == 0 or text[i - 1] != "<")):
            m = _HEREDOC_RE.match(text, i)
            if m:
                pending.append(m)
                i = m.end()
                continue
        if ch == "\n" and pending:
            ends = []
            k = i + 1
            for m in pending:
                word = m.group(2) or m.group(3) or m.group(4)
                found = None
                while k <= n:
                    e = text.find("\n", k)
                    e = n if e < 0 else e
                    ln = text[k:e]
                    if (ln.lstrip("\t") if m.group(1) else ln) == word:
                        found = (k, e)
                        k = e + 1
                        break
                    if e >= n:
                        break
                    k = e + 1
                if not found:
                    break
                ends.append(found)
            if len(ends) == len(pending):
                if len(pending) == 1 and _heredoc_line_is_doc(
                        text[line_start:i]):
                    out.append(text[pos:i + 1])
                    out.append(text[ends[0][0]:ends[0][1]])
                    pos = ends[0][1]
                pending = []
                i = ends[-1][1]                # Koerper nicht quote-scannen
                continue
            pending = []
        if ch == "\n":
            line_start = i + 1
        i += 1
    out.append(text[pos:])
    return "".join(out)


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
    text = strip_doc_heredocs(text)
    ctx = {"cwd": None}          # T-03: per cd bekanntes Verzeichnis
    for segment in split_segments(text):
        analyze_segment(segment, depth, blocks, warns, ctx)


def _shell_c(tokens, depth, blocks, warns):
    """bash/sh/… -c '<text>': text wird ausgefuehrt → rekursiv (Bash-Modus).
    Auch Cluster wie -ec / -xc zaehlen (letztes c = command-string)."""
    for j, t in enumerate(tokens):
        if j == 0:
            continue
        is_c = (t == "-c" or
                (t.startswith("-") and not t.startswith("--")
                 and "c" in t[1:]))
        if is_c and j + 1 < len(tokens):
            analyze_text(tokens[j + 1], depth + 1, blocks, warns)
            break


def analyze_segment(segment, depth, blocks, warns, ctx=None):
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
    if name == "cd":
        if ctx is not None:
            ctx["cwd"] = _cd_target(tokens, ctx.get("cwd"))
        return
    cwd = (ctx or {}).get("cwd")

    # Windows-Shells (Git-Bash am PC): Befehlstext rekursiv pruefen.
    if name.lower() in ("powershell", "pwsh"):
        check_powershell(tokens, depth, blocks, warns)
        return
    if name.lower() == "cmd":
        check_cmd(tokens, depth, blocks, warns)
        return

    # Shell-Wrapper: Inhalt von -c wird ausgefuehrt → rekursiv analysieren.
    if name in SHELLS_WITH_C:
        _shell_c(tokens, depth, blocks, warns)
        return
    if name == "eval":
        analyze_text(" ".join(tokens[1:]), depth + 1, blocks, warns)
        return

    if name == "rm":
        hit = check_rm(tokens, cwd)
        if hit:
            blocks.append(hit)
        return
    if name == "find":
        hit = check_find(tokens, cwd)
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


# Werkzeuge, deren Befehlstext PowerShell-Syntax ist (PC). Alles andere,
# auch Bash und Monitor, laeuft im Bash-Modus.
PS_TOOLS = {"PowerShell", "mcp__terminal__run_in_terminal"}


def main():
    # UTF-8 auf allen drei Kanaelen: unter Windows sind sie sonst cp1252 —
    # stdin scheiterte an Zeichen wie „Ł“ (Dekodierfehler → exit 0 = fail-open),
    # stdout/stderr schrieben „…“ in cp1252 (Befund Setup PC 29.11.).
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    try:
        data = json.load(sys.stdin)
        cmd = ((data.get("tool_input") or {}).get("command", "") or "")
        tool = data.get("tool_name") or ""
    except Exception:
        sys.exit(0)
    if not cmd.strip():
        sys.exit(0)

    blocks, warns = [], []
    try:
        if tool in PS_TOOLS:
            analyze_ps_text(cmd, 0, blocks, warns)
        else:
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

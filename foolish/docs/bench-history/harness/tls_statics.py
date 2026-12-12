#!/usr/bin/env python3
# tls_statics.py IN.c OUT.c - writes IN.c to OUT.c with every mutable static
# variable (file scope or in a function) made _Thread_local, and prints each
# changed line. Nothing else in the file changes.
#
# Why: netclient.c keeps one client in file-scope statics. The bench-history
# client runs one seat a thread, so each thread needs its own copy of that
# state. The milestone's code runs as it is; only the storage class moves.
#
# A line is changed when it starts with "static" (after indentation), is not
# already _Thread_local, inline or a const object (const_object), and has no "(" before its first
# ";", "=", "[" or "{" (a function has one). A "static" line with none of
# those four and no "(" is left alone and reported as UNSURE, so a person
# looks at it.
import re
import sys



def const_object(rest):
    # "static const T x" is read-only. "static const T *x" is not: the pointer
    # (or the array of pointers) can be written, as netclient.c's g_event_base
    # is, unless a "const" follows the last "*" of the declarator.
    if not rest.startswith('const'):
        return False
    cut = [i for i in (rest.find(c) for c in ';=[{(') if i >= 0]
    decl = rest[:min(cut)] if cut else rest
    if '*' not in decl:
        return True
    return re.search(r'\*\s*const\b[^*]*$', decl) is not None


src, dst = sys.argv[1], sys.argv[2]
out = []
changed = unsure = 0
for no, line in enumerate(open(src), 1):
    m = re.match(r'^(\s*)static\s+(.*)$', line)
    if m and not re.match(r'(_Thread_local|__thread|inline)\b', m.group(2)) and not const_object(m.group(2)):
        rest = m.group(2)
        cut = [i for i in (rest.find(c) for c in ';=[{') if i >= 0]
        if not cut and '(' in rest:
            pass   # a function whose parameters go on over lines
        elif not cut:
            print(f"UNSURE {src}:{no}: {line.rstrip()}")
            unsure += 1
        elif '(' not in rest[:min(cut)]:
            line = f"{m.group(1)}static _Thread_local {rest}\n"
            print(f"TLS {src}:{no}: {line.strip()}")
            changed += 1
    out.append(line)
open(dst, 'w').write(''.join(out))
print(f"tls_statics {src}: {changed} made _Thread_local, {unsure} unsure")

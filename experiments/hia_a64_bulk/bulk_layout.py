"""Bound the long file replay independently of the original short-service CPU budget."""
from types import SimpleNamespace
import bulk_route as route
from route import special
import mobile_link as link
from packet import need

CPU_SECONDS = 180


def layout():
    adapter = SimpleNamespace(STATE=route.STATE,MEM=route.MEM,ROLES=route.ROLES,SYSCALLS=route.SYSCALLS)
    original = special(link.rows,router=adapter)

    def rows(addresses):
        code = original(addresses)
        # This private observer sets its own CPU limit. Keep the stack,
        # core-file, syscall, input, memory and text checks unchanged.
        prefix = [("movz",9,0,20),("str",9,19,128),("str",9,19,136),
                  ("movz",0,0,0),("movz",1,0,0),("add_i",2,19,128)]
        hits = [i for i in range(8) if code[i:i+len(prefix)]==prefix]
        need(len(hits)==1,"short observer CPU budget")
        code[hits[0]] = ("movz",9,0,CPU_SECONDS)
        return code

    opts = dict(ORDER=[0,*route.ROLES],COUNT=1+len(route.ROLES),
                SIZE=link.ARENA+route.MEM-link.RW,rows=rows)
    runtime = special(link.runtime,**opts)
    return SimpleNamespace(source=special(link.source,runtime=runtime,**opts),
                           expected=special(link.expected,**opts),descriptors=link.descriptors)

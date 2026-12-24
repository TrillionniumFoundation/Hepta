"""Author AST controls; never execute these Python functions."""
import ast
SOURCE='''
import math
from math import sqrt
def downstream(x:u64)->u64:
    return upstream(x)
def upstream(x:u64)->u64:
    if x == 1:
        y=x+2
    else:
        y=x^3
    return y*2
def bools(x:u64)->bool:
    return x > 1 and x < 9 or x == 3
def chaincmp(x:u64)->bool:
    return 1 < x < 9
def recursive(x:u64)->u64:
    return recursive(x)
def cycle_left(x:u64)->u64:
    return cycle_right(x)
def cycle_right(x:u64)->u64:
    return cycle_left(x)
def calls_cycle(x:u64)->u64:
    return cycle_left(x)
def hidden_memory(x:u64)->u64:
    if x == 1:
        return downstream(x)
    return byte(x,0)
def memory_param(r:readbuf)->u64:
    return byte(r,0)
def memory_return(x:u64)->mutbuf:
    return x
def memory_effect(x:u64)->u64:
    store(x,0,1)
    return 0
def shift(x:u64)->u64:
    return x << 1
def checked_trap(x:u64)->u64:
    return x // 0
def unknown_call(x:u64)->u64:
    return unavailable(x)
def keyword_call(x:u64)->u64:
    return upstream(x=x)
def attribute_call(x:u64)->u64:
    return math.sqrt(x)
def imported_call(x:u64)->u64:
    return sqrt(x)
def loops(x:u64)->u64:
    while x>0:
        x=x-1
    return x
def multiple_targets(x:u64)->u64:
    a=b=x
    return a
def tuple_target(x:u64)->u64:
    a,b=x,x
    return a
def unary(x:u64)->u64:
    return -x
@marker
def decorated(x:u64)->u64:
    return x
def default(x:u64=1)->u64:
    return x
def posonly(x:u64,/)->u64:
    return x
def kwonly(*,x:u64)->u64:
    return x
def kwdefault(*,x:u64=2)->u64:
    return x
def varargs(*x:u64)->u64:
    return 0
def kwargs(**x:u64)->u64:
    return 0
def missing_annotation(x)->u64:
    return x
def wrong_annotation(x:unknown)->u64:
    return x
def wrong_return(x:u64)->unknown:
    return x
def missing_return(x:u64):
    return x
def nested(x:u64)->u64:
    def nested_pure(y:u64)->u64:
        return y
    return x
def no_value(x:u64)->u64:
    return
async def async_total(x:u64)->u64:
    return x
'''
def modules():
 chain='\n'.join(f'def chain_{i}(x:u64)->u64:\n    return '+('x' if i==127 else f'chain_{i+1}(x)')+'\n' for i in range(128))
 return {'controls':ast.parse(SOURCE),'max_128_call_chain':ast.parse(chain)}

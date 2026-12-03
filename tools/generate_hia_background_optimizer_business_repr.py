"""Actual native worker representation extension; prior profiles stay frozen."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_multiversion_future import document
from tools import generate_hia_background_optimizer_business_managed as old
from tools import hia_background_value_repr_source as fmt

ROOT = Path(__file__).resolve().parents[1]
C = dict(old.C)
C.update(fmt.C)


def source_template():
    text = old.source_template()
    needle = '        if count!=1:\n            return quarantine(o,w,5184)'
    assert text.count(needle) == 1
    text = text.replace(needle, '        if count!=1:\n            return repr_begin(o,w,TEMP2,1)')
    needle = '        kind=get(o,RP+16)\n        put(o,E_KIND,kind)\n        if kind==4:'
    assert text.count(needle) == 1
    text = text.replace(needle, '        kind=get(o,RP+16)\n        put(o,E_KIND,kind)\n        if get(o,E_MODE)==0:\n            return repr_begin(o,w,NATIVE_ERROR,0)\n        if kind==4:')
    return text + fmt.SOURCE


def source_program(entry='business'):
    return old.managed.render(source_template(), C, entry)


def main():
    for entry, suffix in (('business',''), ('business_failure','_failure'),
                          ('managed_lifecycle','_lifecycle'), ('managed_repr','_formatter')):
        name = 'background_optimizer_business_repr' + suffix
        tree = document(source_program(entry), name)
        target = ROOT / ('examples/hia_bootstrap/' + name + '.hepta')
        target.write_text(render_assembly(tree))
        print(target.name, target.stat().st_size, len(tree['functions']),
              sum(len(f['blocks']) for f in tree['functions']),
              sum(len(b['ops']) for f in tree['functions'] for b in f['blocks']), flush=True)


if __name__ == '__main__':
    main()

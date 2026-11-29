"""Fixed attribute-store and tuple-unpack authoring primitives."""
from __future__ import annotations
import ast
from tools.hia_native_build_language import Function as _Function, BINARY, OPS

class Function(_Function):
    def assign(self, target, value):
        if isinstance(target, ast.Attribute):
            receiver = self.expression(target.value)
            # SET_ITEM's explicit tagged representation also carries the one
            # fixed attribute-store primitive. HIA selects its exact operands.
            self.effect('SET_ITEM', (receiver, value),
                        raw=(1, self.compiler.literal(target.attr)), count=0,
                        consume=(value, receiver))
        else:
            super().assign(target, value)

    def statements(self, statements):
        for node in statements:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], (ast.Tuple, ast.List))
                    and isinstance(node.value, ast.Tuple)
                    and len(node.targets[0].elts) == len(node.value.elts)
                    and not any(isinstance(value, ast.Starred) for value in node.value.elts)):
                # These fixed tuple displays are unpacked by the original
                # bytecode without creating an intermediate tuple object.
                values = [self.expression(value) for value in node.value.elts]
                for target, value in zip(node.targets[0].elts, values):
                    self.assign(target, value)
            elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Attribute):
                receiver = self.expression(node.target.value)
                left = self.effect('ATTR', (receiver,),
                                   raw=(self.compiler.literal(node.target.attr),))
                right = self.expression(node.value)
                value = self.effect('BINARY', (left, right),
                                    raw=(128 + BINARY[type(node.op).__name__],),
                                    consume=(left, right))
                self.effect('SET_ITEM', (receiver, value),
                            raw=(1, self.compiler.literal(node.target.attr)), count=0,
                            consume=(value, receiver))
            elif isinstance(node, ast.While):
                head, body, done = self.label(), self.label(), self.label()
                self.mark(head)
                self.condition(node.test, body, done)
                self.mark(body)
                self.loop_stack.append((head, done))
                self.statements(node.body)
                self.loop_stack.pop()
                self.jump(head)
                self.mark(done)
                self.statements(node.orelse)
            elif isinstance(node, ast.ImportFrom):
                if (node.level != 1 or node.module != 'hia_machine_plan' or len(node.names) != 1
                        or node.names[0].name != 'VALUE_REGISTERS'):
                    raise ValueError('unreviewed Core lowering import')
                name = node.names[0].name
                value = self.effect('IMPORT', raw=(self.compiler.literal(name),))
                self.assign(ast.Name(id=node.names[0].asname or name, ctx=ast.Store()), value)
            else:
                super().statements((node,))

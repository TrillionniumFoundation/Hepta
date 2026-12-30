# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
from struct import pack,unpack_from


def need(ok,message):
    if not ok:
        raise ValueError(message)


def q(*values):
    return pack("<"+"Q"*len(values),*values)


def word(data,offset):
    return unpack_from("<Q",data,offset)[0]

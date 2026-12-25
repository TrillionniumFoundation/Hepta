"""Frozen native author lexical record schema, independent raw-token transport."""
import struct
MAGIC=int.from_bytes(b'HIALEX01','little');HEADER=64;ROW=32;MAX_INPUT=1048576;MAX_OUTPUT=1048576;MAX_RECORDS=(MAX_OUTPUT-HEADER)//ROW
KIND={'NAME':1,'NUMBER':2,'OP':3,'NEWLINE':4,'INDENT':5,'DEDENT':6,'NL':7,'COMMENT':8,'ENDMARKER':9,'ENCODING':10}
KEYWORD={s:i+1 for i,s in enumerate(('def','return','if','else','while','and','or','True','False'))}
UNSUPPORTED=('None','as','assert','async','await','break','class','continue','del','elif','except','finally','for','from','global','import','in','is','lambda','nonlocal','not','pass','raise','try','with','yield')
OP={s:i+1 for i,s in enumerate(('(',')',':',',','=','+','-','*','&','|','^','<','>','->','==','!=','<=','>=','<<','>>'))}
def read_record(raw):
 a,b,c,v=struct.unpack('<4Q',raw);return {'kind':a&255,'subtype':a>>8,'start':b&0xffffffff,'end':b>>32,'line':c&65535,'col':(c>>16)&65535,'end_line':(c>>32)&65535,'end_col':(c>>48)&65535,'numeric':v}

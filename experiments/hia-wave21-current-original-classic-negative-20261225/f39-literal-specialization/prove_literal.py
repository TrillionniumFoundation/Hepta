"""SMT check for literal-only exact end guard and original fallback."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prove_f39 import check
from author_literal import OFFSETS
decl='(declare-const a (_ BitVec 64))\n(declare-const n (_ BitVec 64))\n(define-fun end () (_ BitVec 64) (bvadd a (_ bv8 64)))\n(define-fun fast () Bool (bvule end n))\n'
decl+='(assert (or '+' '.join(f'(= a (_ bv{x} 64))' for x in OFFSETS)+'))\n'
bounds='(and '+' '.join(f'(and (bvule a (bvadd a (_ bv{i} 64))) (bvult (bvadd a (_ bv{i} 64)) n))' for i in range(8))+')'
out=[check('literal_end_not_wrapped_and_at_recovered',decl,'(or (bvult end (_ bv8 64)) (bvugt end (_ bv488 64)) (not (= a (bvsub end (_ bv8 64)))))'),check('single_guard_equivalent_to_complete_original_word_extent',decl,'(not (= fast (and (bvule a n) (bvule (_ bv8 64) (bvsub n a)))))'),check('fast_implies_all_eight_legal_byte_addresses',decl,'(and fast (not '+bounds+'))'),check('slow_includes_every_short_or_out_of_range_literal_extent',decl,'(and fast (or (bvugt a n) (and (bvule a n) (bvult (bvsub n a) (_ bv8 64)))))')]
result={'status':'PASS_LITERAL_GUARD_SMT','literal_offsets':list(OFFSETS),'lemmas':out,'original_low4_masked_word_lemma':'unchanged exact proof from #2203 and initialized private workspace #2206','fallback':'calls original exact f39(w,at), no changed dynamic/wrap path','scope':'179 static internal callsites only; no public arbitrary end contract'}
Path(sys.argv[1]).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result['status'],len(out))

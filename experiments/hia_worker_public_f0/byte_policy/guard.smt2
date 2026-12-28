; The source checker may choose any Boolean result. Only the immediate
; selection invariant is modeled. No assumptions about specific policies.
(set-logic QF_BV)
(declare-const allow Bool)
(declare-const value (_ BitVec 64))
(declare-const reg (_ BitVec 64))
(define-fun low () Bool (bvule reg #x0000000000000007))
(define-fun safe () Bool (and low (bvule value #x00000000ffffffff)))
(define-fun signed () Bool (and low (bvuge value #xffffffff80000000)))
(define-fun imm () (_ BitVec 32) ((_ extract 31 0) value))
(define-fun expanded () (_ BitVec 64) (ite signed ((_ sign_extend 32) imm) value))
(define-fun selected () (_ BitVec 64) (ite (and safe allow) ((_ zero_extend 32) imm) expanded))
(assert (not (= selected value)))
(check-sat)

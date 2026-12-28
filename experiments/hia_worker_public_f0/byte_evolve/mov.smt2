; Only the value of a low x86-64 register after an immediate move.
; MOV r32,imm32 zero-extends into r64. REX.W C7 /0 sign-extends imm32.
; MOVABS copies the original 64 bits. None of these instructions sets flags.
(set-logic QF_BV)
(declare-const bits (_ BitVec 64))
(declare-const reg (_ BitVec 64))
(define-fun low () Bool (bvule reg #x0000000000000007))
(define-fun pos () Bool (bvule bits #x00000000ffffffff))
(define-fun neg () Bool (bvuge bits #xffffffff80000000))
(define-fun imm () (_ BitVec 32) ((_ extract 31 0) bits))
(define-fun short () (_ BitVec 64) ((_ zero_extend 32) imm))
(define-fun signed () (_ BitVec 64) ((_ sign_extend 32) imm))
(define-fun a () (_ BitVec 64) (ite (and low pos) short bits))
(define-fun b () (_ BitVec 64) (ite (and low pos) short (ite (and low neg) signed bits)))
(assert (or (not (= bits a)) (not (= bits b))))
(check-sat)

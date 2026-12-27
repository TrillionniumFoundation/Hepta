; Integer model of the successful layout only. No HIA instruction semantics.
(set-logic QF_LIA)
(declare-const m Int) ; caller module identifier
(declare-const q Int) ; local alias
(declare-const l Int) ; provider module identifier
(declare-const s Int) ; provider symbol
(declare-const n Int) ; arity
(declare-const a Int) ; caller source
(declare-const b Int) ; provider source
(declare-const i Int) ; parameter scanner ordinal
(declare-const j Int) ; HIAMODC1 slot ordinal
(define-fun alias () Int (+ m 7))
(define-fun lib () Int (+ alias q 1))
(define-fun sym () Int (+ lib l 1))
(define-fun sig () Int (+ sym s 1))
(define-fun decl () Int (+ sig (* 4 (- n 1)) 10))
(define-fun caller_size () Int (+ 258 m q l s a))
(define-fun provider_size () Int (+ 80 l s s b))
(define-fun record () Int (+ 64 m))
(define-fun slots () Int (+ record 40))
(define-fun after_slots () Int (+ slots (* 8 16)))
(define-fun caller_export () Int (+ after_slots q l s))
(define-fun caller_body () Int (+ caller_export 16 5 5))
(define-fun provider_body () Int (+ 64 l 16 s s))
(assert (and (<= 1 m 128) (<= 1 q 128) (<= 1 l 128) (<= 1 s 128) (<= 1 n 6)
             (<= 34 a 4096) (<= 34 b 4096) (< (+ 32 m) a) (< (+ 32 l) b)
             (<= 0 i) (< i n) (<= 0 j 15)
             (<= caller_size 4096) (<= provider_size 4096)))
; SAT. All four maximal identifier lengths and maximal arity are feasible.
(push 1)
(assert (and (= m 128) (= q 128) (= l 128) (= s 128) (= n 6)))
(check-sat)
(pop 1)
; UNSAT. Selected name spans and wide signature windows cannot exceed the declaration.
(push 1)
(assert (not (and (<= 24 decl 576) (<= (+ m 8) decl) (<= (+ m 1 5) decl)
                  (<= (+ alias q) decl) (<= (+ lib l) decl) (<= (+ sym s) decl)
                  (<= (+ sig (* 4 i) 10) decl))))
(check-sat)
(pop 1)
; UNSAT. Packing the exact records fills both private allocations including all sixteen slots.
(push 1)
(assert (not (and (= (+ caller_body a) caller_size) (= (+ provider_body b) provider_size)
                  (= (+ record 168) after_slots) (<= (+ slots (* 8 j) 8) after_slots)
                  (<= 64 caller_size) (<= 64 provider_size) (<= (+ 16 caller_size provider_size) 8208))))
(check-sat)
(pop 1)
; SAT. The combined 8208 byte capacity can be reached at the layout level.
(push 1)
(assert (= (+ 16 caller_size provider_size) 8208))
(check-sat)
(pop 1)
; SAT. One byte short in the app allocation allows a final copy beyond its extent.
(push 1)
(assert (> (+ caller_body a) (- caller_size 1)))
(check-sat)
(pop 1)
; SAT. A 17th slot would overlap the first identifier after the import record.
(push 1)
(assert (> (+ slots (* 8 16) 8) after_slots))
(check-sat)
(pop 1)

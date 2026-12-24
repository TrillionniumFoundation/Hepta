; old-import-literal-collision expected sat
(reset)
(declare-fun module_index () Int)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (< (+ 1022144 (* 8 module_index)) (+ (+ 1022128 (* 8 ssa_slot)) 8)))
      (a!2 (< (+ 1022128 (* 8 ssa_slot)) (+ (+ 1022144 (* 8 module_index)) 8))))
  (and (>= ssa_slot 0)
       (< ssa_slot 2048)
       (>= module_index 0)
       (< module_index 128)
       a!1
       a!2
       (= module_index 0))))
(model-add module_index () Int 0)
(model-add ssa_slot () Int 2)

(check-sat)

; old-export-literal-collision expected sat
(reset)
(declare-fun module_index () Int)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (< (+ 1023168 (* 32 module_index)) (+ (+ 1022128 (* 8 ssa_slot)) 8)))
      (a!2 (< (+ 1022128 (* 8 ssa_slot)) (+ (+ 1023168 (* 32 module_index)) 8))))
  (and (>= ssa_slot 0)
       (< ssa_slot 2048)
       (>= module_index 0)
       (< module_index 128)
       a!1
       a!2
       (= module_index 0))))
(model-add module_index () Int 0)
(model-add ssa_slot () Int 130)

(check-sat)

; new-module-vs-literal-values expected unsat
(reset)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (> (+ (+ 1022128 (* 8 ssa_slot)) 8) 1010448)))
  (and (>= ssa_slot 0)
       (< ssa_slot 2048)
       a!1
       (< (+ 1022128 (* 8 ssa_slot)) 1017872))))

(check-sat)

; new-module-vs-literal-flags expected unsat
(reset)
(declare-fun ssa_slot () Int)
(assert (and (>= ssa_slot 0)
     (< ssa_slot 2048)
     (> (+ (+ 1038512 ssa_slot) 1) 1010448)
     (< (+ 1038512 ssa_slot) 1017872)))

(check-sat)

; new-module-vs-value-name-map expected unsat
(reset)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (> (+ (+ 955152 (* 24 ssa_slot)) 24) 1010448)))
  (and (>= ssa_slot 0)
       (< ssa_slot 2048)
       a!1
       (< (+ 955152 (* 24 ssa_slot)) 1017872))))

(check-sat)

; new-module-vs-block-name-map expected unsat
(reset)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (> (+ (+ 1004304 (* 24 ssa_slot)) 24) 1010448)))
  (and (>= ssa_slot 0)
       (< ssa_slot 256)
       a!1
       (< (+ 1004304 (* 24 ssa_slot)) 1017872))))

(check-sat)

; new-imports-vs-exports expected unsat
(reset)
(declare-fun module_index () Int)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (< (+ 1010704 (* 8 module_index)) (+ (+ 1011728 (* 32 ssa_slot)) 32)))
      (a!2 (< (+ 1011728 (* 32 ssa_slot)) (+ (+ 1010704 (* 8 module_index)) 8))))
  (and (>= module_index 0)
       (< module_index 128)
       (>= ssa_slot 0)
       (< ssa_slot 128)
       a!1
       a!2)))

(check-sat)

; new-exports-vs-wrappers expected unsat
(reset)
(declare-fun module_index () Int)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (< (+ 1011728 (* 32 module_index))
              (+ (+ 1015824 (* 16 ssa_slot)) 16)))
      (a!2 (< (+ 1015824 (* 16 ssa_slot))
              (+ (+ 1011728 (* 32 module_index)) 32))))
  (and (>= module_index 0)
       (< module_index 128)
       (>= ssa_slot 0)
       (< ssa_slot 128)
       a!1
       a!2)))

(check-sat)

; new-wrappers-within-bound expected unsat
(reset)
(declare-fun k!2 () Int)
(declare-fun k!3 () Int)
(declare-fun k!4 () Int)
(declare-fun k!5 () Int)
(declare-fun k!6 () Int)
(declare-fun k!7 () Int)
(declare-fun k!8 () Int)
(declare-fun module_index () Int)
(assert (let ((a!1 (> (+ (+ 1015824 (* 16 module_index)) 16) 1048576)))
(let ((a!2 (or (< (+ 1015824 (* 16 module_index)) 0) a!1)))
  (and (>= module_index 0) (< module_index 128) a!2))))
(model-del k!2)
(model-del k!3)
(model-del k!4)
(model-del k!5)
(model-del k!6)
(model-del k!7)
(model-del k!8)
(model-add module_index
           ()
           Int
           (+ k!2
              (* 2 k!3)
              (* 4 k!4)
              (* 8 k!5)
              (* 16 k!6)
              (* 32 k!7)
              (* 64 k!8)))

(check-sat)

; new-literal-vs-schema-state expected unsat
(reset)
(declare-fun ssa_slot () Int)
(assert (let ((a!1 (> (+ (+ 1022128 (* 8 ssa_slot)) 8) 1048568)))
  (and (>= ssa_slot 0)
       (< ssa_slot 2048)
       (< (+ 1022128 (* 8 ssa_slot)) 1048576)
       a!1)))

(check-sat)

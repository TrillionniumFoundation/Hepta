(declare-fun initial_rsp () (_ BitVec 64))
(declare-fun initial_caller_bytes () (Array (_ BitVec 64) (_ BitVec 8)))
(declare-fun abi_word_0 () (_ BitVec 64))
(assert (bvuge initial_rsp #x0000000000004000))
(assert (bvule initial_rsp #xfffffffffffffff0))
(assert (= (bvand initial_rsp #x000000000000000f) #x0000000000000008))
(assert (let ((a!1 (bvadd #x11
                  (concat ((_ extract 7 7) abi_word_0)
                          (bvnot ((_ extract 6 6) abi_word_0))
                          ((_ extract 5 5) abi_word_0)
                          (bvnot ((_ extract 4 3) abi_word_0))
                          ((_ extract 2 2) abi_word_0)
                          (bvnot ((_ extract 1 1) abi_word_0))
                          ((_ extract 0 0) abi_word_0)))))
(let ((a!2 (and (not (or false))
                (distinct (ite true
                               (concat #x00000000000000 a!1)
                               #x0000000000000000)
                          (ite true
                               (concat #x00000000000000 a!1)
                               #x0000000000000000)))))
  (or (distinct (or false) (or false))
      a!2
      (distinct (ite true initial_caller_bytes initial_caller_bytes)
                (ite true initial_caller_bytes initial_caller_bytes))))))

(check-sat)

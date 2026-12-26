(declare-fun x4 () (_ BitVec 64))
(declare-fun x3 () (_ BitVec 64))
(declare-fun x2 () (_ BitVec 64))
(declare-fun entry () (_ BitVec 64))
(declare-fun sp () (_ BitVec 64))
(declare-fun x28 () (_ BitVec 64))
(declare-fun x27 () (_ BitVec 64))
(declare-fun x26 () (_ BitVec 64))
(declare-fun x25 () (_ BitVec 64))
(declare-fun x24 () (_ BitVec 64))
(declare-fun x23 () (_ BitVec 64))
(declare-fun x22 () (_ BitVec 64))
(declare-fun x21 () (_ BitVec 64))
(declare-fun x20 () (_ BitVec 64))
(declare-fun x19 () (_ BitVec 64))
(declare-fun x18 () (_ BitVec 64))
(declare-fun x30 () (_ BitVec 64))
(assert (let ((a!1 (bvult (bvadd (bvsub sp #x0000000000000010) #xfffffffffffffff0)
                  (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!2 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                #xfffffffffffffff0)
                         #x0000000000000008)
                  (bvsub sp #x0000000000000010)))
      (a!3 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                #xfffffffffffffff0)
                         #x0000000000000008)
                  (bvadd (bvsub sp #x0000000000000010) #xfffffffffffffff0)))
      (a!4 (distinct #x0000000000000000
                     (bvand (bvadd (bvsub sp #x0000000000000010)
                                   #xfffffffffffffff0)
                            #x0000000000000007)))
      (a!5 (bvult (bvadd (bvsub sp #x0000000000000010) #xfffffffffffffff8)
                  (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!6 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                #xfffffffffffffff8)
                         #x0000000000000008)
                  (bvsub sp #x0000000000000010)))
      (a!7 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                #xfffffffffffffff8)
                         #x0000000000000008)
                  (bvadd (bvsub sp #x0000000000000010) #xfffffffffffffff8)))
      (a!8 (distinct #x0000000000000000
                     (bvand (bvadd (bvsub sp #x0000000000000010)
                                   #xfffffffffffffff8)
                            #x0000000000000007)))
      (a!9 (bvult (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffe8)
                  (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!10 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffe8)
                          #x0000000000000008)
                   (bvsub sp #x0000000000000010)))
      (a!11 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffe8)
                          #x0000000000000008)
                   (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffe8)))
      (a!12 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffe8)
                             #x0000000000000007)))
      (a!13 (bvult (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffe0)
                   (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!14 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffe0)
                          #x0000000000000008)
                   (bvsub sp #x0000000000000010)))
      (a!15 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffe0)
                          #x0000000000000008)
                   (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffe0)))
      (a!16 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffe0)
                             #x0000000000000007)))
      (a!17 (bvult (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffd8)
                   (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!18 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffd8)
                          #x0000000000000008)
                   (bvsub sp #x0000000000000010)))
      (a!19 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffd8)
                          #x0000000000000008)
                   (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffd8)))
      (a!20 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffd8)
                             #x0000000000000007)))
      (a!21 (bvult (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffd0)
                   (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!22 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffd0)
                          #x0000000000000008)
                   (bvsub sp #x0000000000000010)))
      (a!23 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffd0)
                          #x0000000000000008)
                   (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffd0)))
      (a!24 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffd0)
                             #x0000000000000007)))
      (a!25 (bvult (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffc8)
                   (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!26 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffc8)
                          #x0000000000000008)
                   (bvsub sp #x0000000000000010)))
      (a!27 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffc8)
                          #x0000000000000008)
                   (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffc8)))
      (a!28 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffc8)
                             #x0000000000000007)))
      (a!29 (bvult (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffc0)
                   (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!30 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffc0)
                          #x0000000000000008)
                   (bvsub sp #x0000000000000010)))
      (a!31 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffc0)
                          #x0000000000000008)
                   (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffc0)))
      (a!32 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffc0)
                             #x0000000000000007)))
      (a!33 (bvult (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffb8)
                   (bvsub (bvsub sp #x0000000000000010) #x0000000000000240)))
      (a!34 (bvugt (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffb8)
                          #x0000000000000008)
                   (bvsub sp #x0000000000000010)))
      (a!35 (bvult (bvadd (bvadd (bvsub sp #x0000000000000010)
                                 #xffffffffffffffb8)
                          #x0000000000000008)
                   (bvadd (bvsub sp #x0000000000000010) #xffffffffffffffb8)))
      (a!36 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffb8)
                             #x0000000000000007)))
      (a!37 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #x0000000000000000)
                             #x000000000000000f)))
      (a!38 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xfffffffffffffff0)
                             #x000000000000000f)))
      (a!39 (distinct #x0000000000000000
                      (bvand (bvadd (bvsub sp #x0000000000000010)
                                    #xffffffffffffffb0)
                             #x000000000000000f)))
      (a!40 (concat #x00000000
                    (bvadd #xffffffff
                           (bvmul ((_ extract 31 0) x2) ((_ extract 31 0) x3))
                           ((_ extract 31 0) x4))))
      (a!41 (bvsub (bvadd (bvmul ((_ extract 31 0) x2) ((_ extract 31 0) x3))
                          ((_ extract 31 0) x4))
                   #x00000001)))
(let ((a!42 (or a!1
                a!2
                a!3
                a!4
                a!5
                a!6
                a!7
                a!8
                a!9
                a!10
                a!11
                a!12
                a!13
                a!14
                a!15
                a!16
                a!17
                a!18
                a!19
                a!20
                a!9
                a!10
                a!11
                a!12
                a!13
                a!14
                a!15
                a!16
                a!21
                a!22
                a!23
                a!24
                a!21
                a!22
                a!23
                a!24
                a!17
                a!18
                a!19
                a!20
                a!25
                a!26
                a!27
                a!28
                a!29
                a!30
                a!31
                a!32
                a!25
                a!26
                a!27
                a!28
                a!29
                a!30
                a!31
                a!32
                a!33
                a!34
                a!35
                a!36
                a!33
                a!34
                a!35
                a!36
                a!1
                a!2
                a!3
                a!4
                a!5
                a!6
                a!7
                a!8
                (distinct x18 x18)
                (distinct x19 x19)
                (distinct x20 x20)
                (distinct x21 x21)
                (distinct x22 x22)
                (distinct x23 x23)
                (distinct x24 x24)
                (distinct x25 x25)
                (distinct x26 x26)
                (distinct x27 x27)
                (distinct x28 x28)
                (distinct (bvsub sp #x0000000000000010)
                          (bvsub sp #x0000000000000010))
                (distinct (bvadd entry #x0000000000000018)
                          (bvadd entry #x0000000000000018))
                a!37
                a!38
                a!39
                a!38
                a!37
                false
                (distinct (bvadd entry #x0000000000000018)
                          (bvadd entry #x0000000000000018))
                false
                (distinct (bvadd (bvsub sp #x0000000000000010)
                                 #x0000000000000010)
                          sp)
                (distinct (bvadd entry #x0000000000000018)
                          (bvadd entry #x0000000000000018))
                (distinct a!40 ((_ zero_extend 32) a!41)))))
  (and (= (bvand sp #x000000000000000f) #x0000000000000000)
       (bvuge sp #x0000000000000250)
       (= (bvand x30 #x0000000000000003) #x0000000000000000)
       (= (bvand entry #x0000000000000003) #x0000000000000000)
       (bvule entry #xfffffffffffffefc)
       a!42))))

(check-sat)

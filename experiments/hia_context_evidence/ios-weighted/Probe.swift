import HIAWeighted

func checkWeighted() {
    precondition(weighted(7, 6, 9, 2) == 49)
    precondition(weighted(0, 0, 0, 1) == UInt64.max)
    precondition(weighted(1 << 40, 3, 9, 2) == (3 << 40) + 7)
    precondition(weighted(1 << 63, 2, 1, 1) == 0)
}

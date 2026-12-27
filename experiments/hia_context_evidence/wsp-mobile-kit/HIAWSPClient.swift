import HIAWSP

// Pass binary64 fields as bit patterns. No pointer or buffer crosses the ABI.
public func checkHIAWSP() -> Bool {
    let one = Double(1).bitPattern
    let negativeZero = Double(-0.0).bitPattern
    return wsp_quality_gate(0, 0, 0, one, 0, 2) == 0
        && wsp_clock_select(11, 17, 6, 6) == 17
        && wsp_local_fosd_select(1, 4, negativeZero, one, 1) == 4
        && weighted(7, 6, 9, 2) == 49
        && merge_bits(0xab, 0x10, 0x0f) == 0x1b
}

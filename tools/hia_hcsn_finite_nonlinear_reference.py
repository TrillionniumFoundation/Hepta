"""Independent word/real enclosures for the finite HCSN nonlinear component.

Prepared comparison source, not observed HIA/native evidence. Word evaluation
uses the repository's exact finite RNE primitives. Real intervals independently
use 1280-bit outward dyadics, not this component's rounded20-term polynomial.
No libm, Python floating transcendental, model, solver or process is called.
"""
from __future__ import annotations

from fractions import Fraction
from hepta.hia_f64_reference import add_bits, mul_bits, div_bits, finite_bits
from tools.hia_expm1_negative2_reference import (
    word_reference as old_expm1_word, as_fraction, rational_record,
)

SIGN = 1 << 63
MASK = SIGN - 1
ONE = 0x3ff0000000000000
TWO = 0x4000000000000000
HALF = 0x3fe0000000000000
TINY = 0x3c90000000000000
FORTY = 0x4044000000000000
CUTOFF_BELOW = 0x40874910d52d3051
CUTOFF_ABOVE = 0x40874910d52d3052
MAX_FINITE = 0x7fefffffffffffff
MAGIC = b"HCNL011\0"
U = Fraction(1, 1 << 53)
NU = Fraction(1, 1 << 1075)
THETA = 528895 * U
RHO = THETA / (1 - THETA)
ABSOLUTE_BOUNDS = {1:129*U, 2:128*U, 3:512*U, 4:256*U}
OP_NAMES = {1:"exp_neg_abs", 2:"log1p_unit", 3:"softplus", 4:"sigmoid"}
COEFFICIENTS = (
    0x3ff0000000000000,  # RN64(1/1)
    0x3fd5555555555555,  # RN64(1/3)
    0x3fc999999999999a,  # RN64(1/5)
    0x3fc2492492492492,  # RN64(1/7)
    0x3fbc71c71c71c71c,  # RN64(1/9)
    0x3fb745d1745d1746,  # RN64(1/11)
    0x3fb3b13b13b13b14,  # RN64(1/13)
    0x3fb1111111111111,  # RN64(1/15)
    0x3fae1e1e1e1e1e1e,  # RN64(1/17)
    0x3faaf286bca1af28,  # RN64(1/19)
    0x3fa8618618618618,  # RN64(1/21)
    0x3fa642c8590b2164,  # RN64(1/23)
    0x3fa47ae147ae147b,  # RN64(1/25)
    0x3fa2f684bda12f68,  # RN64(1/27)
    0x3fa1a7b9611a7b96,  # RN64(1/29)
    0x3fa0842108421084,  # RN64(1/31)
    0x3f9f07c1f07c1f08,  # RN64(1/33)
    0x3f9d41d41d41d41d,  # RN64(1/35)
    0x3f9bacf914c1bad0,  # RN64(1/37)
    0x3f9a41a41a41a41a,  # RN64(1/39)
)


def nonnegative(word):
    return not (word & SIGN) or word & MASK == 0


def log_domain(word):
    finite_bits(word)
    return nonnegative(word) and word & MASK <= ONE


def frame(operation, word):
    if type(operation) is not int or operation not in OP_NAMES:
        raise ValueError("fixed operation1..4 required")
    if type(word) is not int or not 0 <= word < 1 << 64:
        raise ValueError("one raw u64 required")
    return (MAGIC + operation.to_bytes(8,"little") + (1).to_bytes(8,"little")
            + bytes(8) + word.to_bytes(8,"little"))


class Arithmetic:
    def __init__(self):
        self.rounded_calls = 0
        self.trace = []
    def add(self,a,b):
        self.rounded_calls += 1
        return add_bits(a,b)
    def mul(self,a,b):
        self.rounded_calls += 1
        return mul_bits(a,b)
    def div(self,a,b):
        self.rounded_calls += 1
        return div_bits(a,b)


def _exp_abs(word, ar):
    mag = finite_bits(word) & MASK
    if mag >= CUTOFF_ABOVE:
        ar.trace.append({"kind":"exp", "cutoff_zero":True, "outer_halvings":0,
                         "below_cut_zero_clamped":False})
        return 0
    reduced, k = mag, 0
    while reduced > TWO:
        if k >= 9:
            raise AssertionError("fixed exp range-reduction bound")
        reduced = ar.mul(reduced,HALF)
        k += 1
    old = old_expm1_word(reduced | SIGN)
    ar.rounded_calls += old["rounded_arithmetic_calls"]
    y = ar.add(ONE,old["word"])
    for _ in range(k):
        y = ar.mul(y,y)
    clamped = y == 0
    ar.trace.append({"kind":"exp", "cutoff_zero":False, "outer_halvings":k,
                     "below_cut_zero_clamped":clamped,
                     "original_expm1":{**old,"word":format(old["word"],"016x")}})
    return 1 if clamped else y


def _log_unit(word, ar):
    word = finite_bits(word)
    if not log_domain(word):
        raise ValueError("log1p finite [0,1], either zero, required")
    if word & MASK <= TINY:
        ar.trace.append({"kind":"log", "tiny_exact_word":True})
        return word
    w = ar.div(word, ar.add(TWO,word))
    v = ar.mul(w,w)
    p = COEFFICIENTS[-1]
    for coefficient in reversed(COEFFICIENTS[:-1]):
        p = ar.add(coefficient,ar.mul(v,p))
    ar.trace.append({"kind":"log", "tiny_exact_word":False, "terms":20})
    return ar.mul(ar.mul(TWO,w),p)


def word_reference(operation, word):
    if type(operation) is not int or operation not in OP_NAMES:
        raise ValueError("fixed operation1..4 required")
    word = finite_bits(word)
    ar = Arithmetic()
    if operation == 1:
        result = _exp_abs(word,ar)
    elif operation == 2:
        result = _log_unit(word,ar)
    elif nonnegative(word) and word & MASK >= FORTY:
        result = word if operation == 3 else ONE
        ar.trace.append({"kind":"positive40_shortcut", "operation":operation})
    else:
        e = _exp_abs(word,ar)
        if operation == 3:
            l = _log_unit(e,ar)
            result = ar.add(word,l) if nonnegative(word) else l
        else:
            result = ar.div(ONE if nonnegative(word) else e,ar.add(ONE,e))
    finite_bits(result)
    return {"word":result, "operation":operation, "name":OP_NAMES[operation],
            "rounded_arithmetic_calls":ar.rounded_calls, "trace":ar.trace}


# Independent real interval arithmetic, deliberately different from the HIA.
# One common outward grid keeps denominators bounded while retaining205 bits
# beneath the half-minsub scale. Returned rational tails stay exact.
GRID_BITS = 1280
GRID = 1 << GRID_BITS
MAX_INTEGER_BITS = 8192


def _checked(value):
    value = Fraction(value)
    if max(abs(value.numerator).bit_length(),value.denominator.bit_length()) > MAX_INTEGER_BITS:
        raise ArithmeticError("independent oracle integer bound exceeded")
    return value


def _down(value):
    value = _checked(value)
    return Fraction((value.numerator * GRID) // value.denominator,GRID)


def _up(value):
    value = _checked(value)
    return Fraction(-((-value.numerator * GRID) // value.denominator),GRID)


def _iadd(a,b):
    return _down(a[0]+b[0]),_up(a[1]+b[1])


def _imul(a,b):
    candidates = [_checked(x*y) for x in a for y in b]
    return _down(min(candidates)),_up(max(candidates))


def _idiv_positive(a,divisor):
    divisor = _checked(divisor)
    if divisor <= 0:
        raise ValueError("positive exact divisor")
    return _down(a[0]/divisor),_up(a[1]/divisor)


def exp_real_interval(magnitude):
    """Enclose the real exp(-a), using33 alternating terms and <=13 squares."""
    a = _checked(magnitude)
    if a < 0:
        raise ValueError("nonnegative magnitude")
    if a == 0:
        return Fraction(1),Fraction(1)
    if a >= as_fraction(CUTOFF_ABOVE):
        # Strict certificate from1075ln2, not a floating underflow observation.
        return Fraction(0),NU
    r,k = -a,0
    while -r > Fraction(1,8):
        r /= 2
        k += 1
    if k > 13:
        raise AssertionError("real oracle reduction bound")
    term = (Fraction(1),Fraction(1))
    partial = (Fraction(0),Fraction(0))
    even_upper = None
    for n in range(1,34):
        term = _idiv_positive(_imul(term,(r,r)),n)
        partial = _iadd(partial,term)
        if n == 32:
            even_upper = partial[1]
    if even_upper is None:
        raise AssertionError("even Taylor bound")
    lo,hi = max(Fraction(0),1+partial[0]),min(Fraction(1),1+even_upper)
    if not 0 <= lo <= hi <= 1:
        raise AssertionError("initial exp enclosure")
    for _ in range(k):
        lo,hi = max(Fraction(0),_down(lo*lo)),min(Fraction(1),_up(hi*hi))
    return lo,hi


def log_real_interval(value):
    """Enclose real log1p(z), with independent48-term positive atanh series."""
    z = _checked(value)
    if not 0 <= z <= 1:
        raise ValueError("real log1p domain")
    if z <= Fraction(1,1<<54):
        return z-z*z/2,z
    w = z/(2+z)
    wi = (_down(w),_up(w))
    square = _imul(wi,wi)
    term = wi
    total = (Fraction(0),Fraction(0))
    for j in range(48):
        total = _iadd(total,_idiv_positive(term,2*j+1))
        if j != 47:
            term = _imul(term,square)
    tail = 2*Fraction(1,3)**97/(97*(1-Fraction(1,9)))
    return _down(2*total[0]),_up(2*total[1]+tail)


def real_interval(operation, word):
    word = finite_bits(word)
    if operation not in OP_NAMES:
        raise ValueError("operation")
    x = as_fraction(word)
    if operation == 1:
        return exp_real_interval(abs(x))
    if operation == 2:
        if not log_domain(word):
            raise ValueError("log domain")
        return log_real_interval(x)
    if x >= 40:
        return ((x,x+Fraction(1,1<<57)) if operation == 3
                else (1-Fraction(1,1<<57),Fraction(1)))
    lo,hi = exp_real_interval(abs(x))
    if operation == 3:
        result = (log_real_interval(lo)[0],log_real_interval(hi)[1])
        return result if x < 0 else (x+result[0],x+result[1])
    if x < 0:
        return lo/(1+lo),hi/(1+hi)
    return 1/(1+hi),1/(1+lo)


def ideal_zero_class(operation, word):
    """Ideal real-RNE zero class proved analytically, not libm observation."""
    finite_bits(word)
    mag = word & MASK
    if operation == 1:
        return mag >= CUTOFF_ABOVE
    if operation == 2:
        if not log_domain(word):
            raise ValueError("log domain")
        return mag == 0
    if operation in (3,4):
        return bool(word & SIGN) and mag >= CUTOFF_ABOVE
    raise ValueError("operation")


def check_observed(operation, word, returned_word):
    expected = word_reference(operation,word)
    if returned_word != expected["word"]:
        raise AssertionError("observed word differs from finite nonlinear profile")
    value = as_fraction(returned_word)
    lo,hi = real_interval(operation,word)
    if not lo <= hi:
        raise AssertionError("real interval direction")
    upper = max(abs(value-lo),abs(value-hi))
    bound = ABSOLUTE_BOUNDS[operation]
    if upper > bound:
        raise AssertionError("independent real error enclosure exceeds component bound")
    if bool(returned_word & MASK == 0) != ideal_zero_class(operation,word):
        raise AssertionError("ideal zero/nonzero classification differs")
    if operation in (1,4) and not 0 <= value <= 1:
        raise AssertionError("exp/sigmoid range")
    if operation in (2,3) and value < 0:
        raise AssertionError("log/softplus range")
    mixed = None
    if operation == 1:
        mixed = RHO*lo+5*NU
        if upper > mixed:
            raise AssertionError("mixed exp error enclosure exceeds bound")
    return {
        "operation":operation,"name":OP_NAMES[operation],
        "input_word_hex":format(word,"016x"),
        "observed_word_hex":format(returned_word,"016x"),
        "expected_word_hex":format(expected["word"],"016x"),
        "word_reference":{**expected,"word":format(expected["word"],"016x")},
        "real_oracle_lower":rational_record(lo),"real_oracle_upper":rational_record(hi),
        "real_error_upper":rational_record(upper),"absolute_bound":rational_record(bound),
        "exp_mixed_bound_using_oracle_lower":None if mixed is None else rational_record(mixed),
        "ideal_zero_class":ideal_zero_class(operation,word),
        "strict_positive_gain_predicate_on_this_scalar":(value>0 if operation==3 else None),
        "correctly_rounded_all_values_claim":False,
        "Rust_libm_bit_equivalence_claim":False,"full166_forward_claim":False,
    }


def verify_literal_certificate(certificate):
    """Independent exact checks of the source constants; no transcendental call."""
    if certificate["schema"] != "hepta.hcsn-finite-nonlinear-literals.v1":
        raise ValueError("literal schema")
    def qr(record):
        return Fraction(int(record["numerator"]),int(record["denominator"]))
    lower = sum((Fraction(2,(2*k+1)*3**(2*k+1)) for k in range(64)),Fraction(0))
    tail = Fraction(9,4*129*3**129)
    upper = lower+tail
    if (qr(certificate["ln2"]["lower"]),qr(certificate["ln2"]["upper"])) != (lower,upper):
        raise AssertionError("fixed64-term ln2 enclosure differs")
    if not (as_fraction(CUTOFF_BELOW) < 1075*lower
            and 1075*upper < as_fraction(CUTOFF_ABOVE)
            and CUTOFF_ABOVE == CUTOFF_BELOW+1):
        raise AssertionError("strict adjacent cutoff words")
    if not (1075*lower-as_fraction(CUTOFF_BELOW)>Fraction(1,1<<60)
            and as_fraction(CUTOFF_ABOVE)-1075*upper>Fraction(1,1<<60)):
        raise AssertionError("underflow boundary margins")
    if not (57*upper<40 and as_fraction(CUTOFF_ABOVE)<746):
        raise AssertionError("shortcut/range-reduction inequalities")
    if not (1075*upper-as_fraction(CUTOFF_BELOW)<lower):
        raise AssertionError("below-cut real exp<two-nu inequality")
    if len(certificate["coefficients"]) !=20:
        raise AssertionError("coefficient count")
    for j,(word,row) in enumerate(zip(COEFFICIENTS,certificate["coefficients"])):
        target = Fraction(1,2*j+1)
        if row["odd"] != 2*j+1 or int(row["word"]["u64"]) != word:
            raise AssertionError("exact coefficient source mapping")
        center=as_fraction(word)
        if target!=center:
            left=(as_fraction(word-1)+center)/2
            right=(center+as_fraction(word+1))/2
            if not left<=target<=right or (target in (left,right) and word&1):
                raise AssertionError("coefficient nearest-even cell")
        if abs(center-target)>U*target:
            raise AssertionError("coefficient relative bound")
    w=Fraction(3,8)
    if not (2*w**41/(41*(1-w*w))<U/64 and Fraction(3,4)*(1+U)<Fraction(4,5)):
        raise AssertionError("log tail or additive contraction")
    if not (Fraction(60,163)+129*U<Fraction(369,1000) and THETA<1):
        raise AssertionError("base range or multiplicative product")
    return {"fixed_terms":64,"coefficient_count":20,"all_exact_rational_checks":True,
            "HIA_or_native_run":False}


def signed_magnitude_cases():
    """Representational boundaries of this algorithm, fixed before execution."""
    values={0,1,0x000fffffffffffff,0x0010000000000000,MAX_FINITE}
    centers=(TINY,ONE,TWO,0x4010000000000000,0x4020000000000000,
             0x4030000000000000,0x4040000000000000,0x4050000000000000,
             0x4060000000000000,0x4070000000000000,0x4080000000000000,
             FORTY,CUTOFF_BELOW,CUTOFF_ABOVE,0x4087500000000000)
    for center in centers:
        values.update(v for v in (center-1,center,center+1) if 0<=v<=MAX_FINITE)
    return tuple(v|sign for sign in (0,SIGN) for v in sorted(values))


def log_cases():
    values={0,1,0x000fffffffffffff,0x0010000000000000}
    for center in (TINY,HALF,ONE):
        values.update(v for v in (center-1,center,center+1) if 0<=v<=ONE)
    return (SIGN,)+tuple(sorted(values))


def accepted_cases():
    for operation in (1,3,4):
        for word in signed_magnitude_cases():
            yield operation,word
    for word in log_cases():
        yield 2,word


def nonfinite_words():
    return (0x7ff0000000000000,0xfff0000000000000,
            0x7ff8000000000001,0xfff8000000000001,
            0x7ff0000000000001,0xfff0000000000001)


def log_refusals():
    return (SIGN|1,SIGN|ONE,ONE+1,MAX_FINITE,SIGN|MAX_FINITE)

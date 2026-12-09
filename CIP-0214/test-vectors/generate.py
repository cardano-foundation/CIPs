#!/usr/bin/env python3
"""
Reference encoder and test-vector generator for
CIP-0214: Typed Structured Data Hashing and Signing.

Standard library only (Python >= 3.8). Run from anywhere:

    python3 generate.py           # (re)writes vectors.json next to this file
    python3 generate.py --check   # fails if vectors.json is out of date

This file is a readable reference for the specification, not a production
library. The production SDK is a separate deliverable.
"""

import copy
import hashlib
import json
import os
import re
import sys

# ---------------------------------------------------------------------------
# Hashes
# ---------------------------------------------------------------------------


def blake2b_256(b: bytes) -> bytes:
    return hashlib.blake2b(b, digest_size=32).digest()


def blake2b_224(b: bytes) -> bytes:
    return hashlib.blake2b(b, digest_size=28).digest()


# ---------------------------------------------------------------------------
# Plutus Data and its serialisation (the output of the `serialiseData` builtin)
# ---------------------------------------------------------------------------


class I:  # Plutus Data integer
    def __init__(self, v: int):
        self.v = v


class B:  # Plutus Data byte string
    def __init__(self, v: bytes):
        self.v = v


class L:  # Plutus Data list
    def __init__(self, v: list):
        self.v = v


class C:  # Plutus Data constructor application
    def __init__(self, tag: int, fields: list):
        self.tag = tag
        self.fields = fields


def _head(major: int, n: int) -> bytes:
    if n < 24:
        return bytes([(major << 5) | n])
    for ai, size in ((24, 1), (25, 2), (26, 4), (27, 8)):
        if n < 1 << (8 * size):
            return bytes([(major << 5) | ai]) + n.to_bytes(size, "big")
    raise ValueError("CBOR argument out of range")


def _bytes(b: bytes) -> bytes:
    if len(b) <= 64:
        return _head(2, len(b)) + b
    chunks = b"".join(_head(2, len(b[i:i + 64])) + b[i:i + 64] for i in range(0, len(b), 64))
    return b"\x5f" + chunks + b"\xff"


def _nat_bytes(n: int) -> bytes:
    return n.to_bytes((n.bit_length() + 7) // 8, "big")


def serialise_data(d) -> bytes:
    if isinstance(d, I):
        v = d.v
        if 0 <= v < 1 << 64:
            return _head(0, v)
        if -(1 << 64) <= v < 0:
            return _head(1, -1 - v)
        if v >= 1 << 64:
            return b"\xc2" + _bytes(_nat_bytes(v))
        return b"\xc3" + _bytes(_nat_bytes(-1 - v))
    if isinstance(d, B):
        return _bytes(d.v)
    if isinstance(d, L):
        if not d.v:
            return b"\x80"
        return b"\x9f" + b"".join(serialise_data(x) for x in d.v) + b"\xff"
    if isinstance(d, C):
        if not 0 <= d.tag < 7:
            raise ValueError("only constructor tags 0..6 are used by this standard")
        return _head(6, 121 + d.tag) + serialise_data(L(d.fields))
    raise TypeError(d)


# ---------------------------------------------------------------------------
# Bech32 (BIP-173, without the 90-character limit, as used by CIP-5)
# ---------------------------------------------------------------------------

_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _polymod(values):
    gen = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for v in values:
        top = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ v
        for i in range(5):
            if (top >> i) & 1:
                chk ^= gen[i]
    return chk


def _hrp_expand(hrp):
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]


def _convertbits(data, frombits, tobits, pad):
    acc, bits, out, maxv = 0, 0, [], (1 << tobits) - 1
    for v in data:
        acc = (acc << frombits) | v
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            out.append((acc >> bits) & maxv)
    if pad and bits:
        out.append((acc << (tobits - bits)) & maxv)
    elif not pad and (bits >= frombits or (acc << (tobits - bits)) & maxv):
        raise ValueError("invalid bech32 padding")
    return out


def bech32_encode(hrp: str, data: bytes) -> str:
    d5 = _convertbits(data, 8, 5, True)
    pm = _polymod(_hrp_expand(hrp) + d5 + [0] * 6) ^ 1
    checksum = [(pm >> 5 * (5 - i)) & 31 for i in range(6)]
    return hrp + "1" + "".join(_CHARSET[x] for x in d5 + checksum)


def bech32_decode(s: str):
    if s.lower() != s and s.upper() != s:
        raise ValueError("mixed-case bech32")
    s = s.lower()
    pos = s.rfind("1")
    if pos < 1 or pos + 7 > len(s):
        raise ValueError("malformed bech32")
    hrp, data = s[:pos], []
    for ch in s[pos + 1:]:
        if ch not in _CHARSET:
            raise ValueError("invalid bech32 character")
        data.append(_CHARSET.index(ch))
    if _polymod(_hrp_expand(hrp) + data) != 1:
        raise ValueError("bad bech32 checksum")
    return hrp, bytes(_convertbits(data[:-6], 5, 8, False))


# ---------------------------------------------------------------------------
# Ed25519 signing (RFC 8032, section 6 reference implementation)
# ---------------------------------------------------------------------------

_p = 2**255 - 19
_d = -121665 * pow(121666, _p - 2, _p) % _p
_q = 2**252 + 27742317777372353535851937790883648493
_sqrt_m1 = pow(2, (_p - 1) // 4, _p)


def _pt_add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % _p
    Bv = (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    Cv = 2 * P[3] * Q[3] * _d % _p
    D = 2 * P[2] * Q[2] % _p
    E, F, G, H = Bv - A, D - Cv, D + Cv, Bv + A
    return (E * F, G * H, F * G, E * H)


def _pt_mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _pt_add(Q, P)
        P = _pt_add(P, P)
        s >>= 1
    return Q


def _recover_x(y, sign):
    x2 = (y * y - 1) * pow(_d * y * y + 1, _p - 2, _p)
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p:
        x = x * _sqrt_m1 % _p
    if (x & 1) != sign:
        x = _p - x
    return x


_gy = 4 * pow(5, _p - 2, _p) % _p
_gx = _recover_x(_gy, 0)
_G = (_gx, _gy, 1, _gx * _gy % _p)


def _compress(P):
    zinv = pow(P[2], _p - 2, _p)
    x, y = P[0] * zinv % _p, P[1] * zinv % _p
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _expand(secret):
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def ed25519_public_key(secret: bytes) -> bytes:
    return _compress(_pt_mul(_expand(secret)[0], _G))


def ed25519_sign(secret: bytes, msg: bytes) -> bytes:
    a, prefix = _expand(secret)
    A = _compress(_pt_mul(a, _G))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % _q
    R = _compress(_pt_mul(r, _G))
    k = int.from_bytes(hashlib.sha512(R + A + msg).digest(), "little") % _q
    return R + ((r + k * a) % _q).to_bytes(32, "little")


# ---------------------------------------------------------------------------
# The standard
# ---------------------------------------------------------------------------

VERSION = 1
MAGIC = b"CardanoTypedData" + bytes([VERSION])
DOMAIN_TYPE = "CardanoDomain"

# (name, type) in canonical order; a domain uses an in-order subset of these.
DOMAIN_FIELDS = [
    ("name", "string"),
    ("version", "string"),
    ("networkId", "uint"),
    ("networkMagic", "uint"),
    ("verifyingScriptHash", "scripthash"),
    ("verifyingAddress", "address"),
    ("anchorUtxo", "utxoref"),
    ("policyId", "policyid"),
    ("salt", "bytes32"),
]
DOMAIN_REQUIRED = {"name", "networkId", "networkMagic"}
MAINNET_MAGIC = 764824073
NETWORKS = {"mainnet": (1, MAINNET_MAGIC), "preprod": (0, 1), "preview": (0, 2)}

# Atomic type token -> fixed byte length (None = variable) for byte-like tokens.
BYTE_TYPES = {"bytes": None, "pubkeyhash": 28, "scripthash": 28, "policyid": 28, "txid": 32}
BYTE_TYPES.update({"bytes%d" % n: n for n in range(1, 65)})
INT_TYPES = {"int": False, "uint": True, "lovelace": True, "posixtime": False, "slot": True}  # True = non-negative
ATOMIC = set(BYTE_TYPES) | set(INT_TYPES) | {"bool", "string", "address", "assetname", "utxoref"}

IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
TYPE_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)((?:\[(?:[1-9][0-9]*)?\])*)\Z")
RESERVED_RE = re.compile(r"bytes[0-9]+\Z")
DIM_RE = re.compile(r"\[([0-9]*)\]")
HEX_RE = re.compile(r"(?:[0-9a-fA-F]{2})*\Z")
INT_STR_RE = re.compile(r"-?(?:0|[1-9][0-9]*)\Z")
MAX_SAFE = 2**53 - 1
ADDRESS_HRPS = {"addr", "addr_test", "stake", "stake_test"}


class TypedDataError(Exception):
    def __init__(self, code, detail=""):
        super().__init__("%s: %s" % (code, detail))
        self.code = code


def parse_type(t):
    """'Foo[][3]' -> ('Foo', [None, 3]) -- outermost dimension last."""
    if not isinstance(t, str):
        raise TypedDataError("malformed-type", repr(t))
    m = TYPE_RE.match(t)
    if not m:
        raise TypedDataError("malformed-type", t)
    dims = [int(x) if x else None for x in DIM_RE.findall(m.group(2))]
    return m.group(1), dims


def validate_types(types):
    if not isinstance(types, dict):
        raise TypedDataError("malformed-types")
    if DOMAIN_TYPE not in types:
        raise TypedDataError("missing-domain-type")
    for name, members in types.items():
        if not IDENT_RE.match(name):
            raise TypedDataError("malformed-type-name", name)
        if name in ATOMIC or RESERVED_RE.match(name):
            raise TypedDataError("reserved-type-name", name)
        if not isinstance(members, list) or not members:
            raise TypedDataError("empty-struct", name)
        seen = set()
        for m in members:
            if not isinstance(m, dict) or set(m) != {"name", "type"}:
                raise TypedDataError("malformed-member", name)
            if not isinstance(m["name"], str) or not IDENT_RE.match(m["name"]):
                raise TypedDataError("malformed-member-name", "%s.%r" % (name, m["name"]))
            if m["name"] in seen:
                raise TypedDataError("duplicate-member", "%s.%s" % (name, m["name"]))
            seen.add(m["name"])
            base, _ = parse_type(m["type"])
            if base not in ATOMIC and base not in types:
                raise TypedDataError("unknown-type", m["type"])
            if base == DOMAIN_TYPE:
                raise TypedDataError("domain-type-referenced", name)
    # CardanoDomain must be an in-order subset of the canonical field list.
    declared = [(m["name"], m["type"]) for m in types[DOMAIN_TYPE]]
    it = iter(DOMAIN_FIELDS)
    if not all(f in it for f in declared):
        raise TypedDataError("invalid-domain-type", "fields must be an in-order subset of the canonical list")
    if not DOMAIN_REQUIRED <= {n for n, _ in declared}:
        raise TypedDataError("invalid-domain-type", "name, networkId and networkMagic are required")


def struct_dependencies(types, primary):
    found, stack = set(), [primary]
    while stack:
        t = stack.pop()
        if t in found:
            continue
        found.add(t)
        for m in types[t]:
            base, _ = parse_type(m["type"])
            if base in types:
                stack.append(base)
    found.discard(primary)
    return sorted(found, key=lambda s: s.encode("ascii"))


def encode_type(types, primary):
    def one(t):
        return t + "(" + ",".join(m["type"] + " " + m["name"] for m in types[t]) + ")"
    return "".join(one(t) for t in [primary] + struct_dependencies(types, primary))


def type_hash(types, primary):
    return blake2b_256(encode_type(types, primary).encode("ascii"))


def _int_value(v, nonneg, where):
    if isinstance(v, bool) or not isinstance(v, (int, str)):
        raise TypedDataError("invalid-value", "%s: integer expected" % where)
    if isinstance(v, int):
        if abs(v) > MAX_SAFE:
            raise TypedDataError("invalid-value", "%s: integers beyond 2^53-1 must be strings" % where)
        n = v
    else:
        if not INT_STR_RE.match(v) or v == "-0":
            raise TypedDataError("invalid-value", "%s: malformed integer string" % where)
        n = int(v)
    if nonneg and n < 0:
        raise TypedDataError("invalid-value", "%s: must be non-negative" % where)
    return n


def _hex_value(v, where):
    if not isinstance(v, str) or not HEX_RE.match(v):
        raise TypedDataError("invalid-value", "%s: hex string expected" % where)
    return bytes.fromhex(v)


def _pointer_ok(b: bytes) -> bool:
    """Exactly three CIP-19 variable-length naturals, each in shortest form, and nothing else."""
    i = 0
    for _ in range(3):
        if i >= len(b) or b[i] == 0x80:  # missing number, or a redundant leading zero group
            return False
        while b[i] & 0x80:
            i += 1
            if i >= len(b):
                return False
        i += 1
    return i == len(b)


def _address_value(v, where):
    """Raw CIP-19 address bytes, validated per section 7.2 of the CIP."""
    def bad(msg):
        return TypedDataError("invalid-value", "%s: %s" % (where, msg))

    if not isinstance(v, str) or not v:
        raise bad("address expected")
    hrp = None
    if HEX_RE.match(v):
        raw = bytes.fromhex(v)
    else:
        try:
            hrp, raw = bech32_decode(v)
        except ValueError as e:
            raise bad(str(e))
        if hrp not in ADDRESS_HRPS:
            raise bad("unexpected bech32 prefix %s" % hrp)
    if not raw:
        raise bad("empty address")
    kind, network = raw[0] >> 4, raw[0] & 0x0F
    if kind not in (0, 1, 2, 3, 4, 5, 6, 7, 14, 15):
        raise bad("unsupported address type %d" % kind)  # 8 = Byron, 9..13 unassigned
    if network not in (0, 1):
        raise bad("network id %d is neither 0 nor 1" % network)
    if kind <= 3:
        ok = len(raw) == 57
    elif kind <= 5:
        ok = len(raw) > 29 and _pointer_ok(raw[29:])
    else:
        ok = len(raw) == 29
    if not ok:
        raise bad("malformed address of type %d" % kind)
    if hrp is not None:
        expected = ("stake" if kind >= 14 else "addr") + ("" if network == 1 else "_test")
        if hrp != expected:
            raise bad("bech32 prefix %s does not match the header (expected %s)" % (hrp, expected))
    return raw


def enc(types, t, v, where, trace):
    """The per-member encoding `enc`, returning a Plutus Data value."""
    base, dims = parse_type(t)
    if dims:
        n = dims[-1]
        inner = base + "".join("[%s]" % ("" if d is None else d) for d in dims[:-1])
        if not isinstance(v, list):
            raise TypedDataError("invalid-value", "%s: array expected" % where)
        if n is not None and len(v) != n:
            raise TypedDataError("invalid-value", "%s: expected %d elements" % (where, n))
        data = L([enc(types, inner, e, "%s[%d]" % (where, i), trace) for i, e in enumerate(v)])
        ser = serialise_data(data)
        h = blake2b_256(ser)
        trace.append({"kind": "array", "type": t, "path": where, "data": data, "encoded": ser.hex(), "hash": h.hex()})
        return B(h)
    if base in types:
        return B(hash_struct(types, base, v, where, trace))
    if base == "bool":
        if not isinstance(v, bool):
            raise TypedDataError("invalid-value", "%s: boolean expected" % where)
        return I(1 if v else 0)
    if base in INT_TYPES:
        return I(_int_value(v, INT_TYPES[base], where))
    if base in BYTE_TYPES:
        b = _hex_value(v, where)
        if BYTE_TYPES[base] is not None and len(b) != BYTE_TYPES[base]:
            raise TypedDataError("invalid-value", "%s: expected %d bytes" % (where, BYTE_TYPES[base]))
        return B(b)
    if base == "assetname":
        b = _hex_value(v, where)
        if len(b) > 32:
            raise TypedDataError("invalid-value", "%s: asset name longer than 32 bytes" % where)
        return B(b)
    if base == "string":
        if not isinstance(v, str):
            raise TypedDataError("invalid-value", "%s: string expected" % where)
        try:
            return B(v.encode("utf-8"))
        except UnicodeEncodeError:
            raise TypedDataError("invalid-value", "%s: not valid Unicode" % where)
    if base == "address":
        return B(_address_value(v, where))
    if base == "utxoref":
        if not isinstance(v, dict) or set(v) != {"txId", "index"}:
            raise TypedDataError("invalid-value", "%s: {txId, index} expected" % where)
        txid = _hex_value(v["txId"], where + ".txId")
        if len(txid) != 32:
            raise TypedDataError("invalid-value", "%s.txId: expected 32 bytes" % where)
        return C(0, [B(txid), I(_int_value(v["index"], True, where + ".index"))])
    raise TypedDataError("unknown-type", t)


def encode_data_value(types, t, obj, where, trace):
    if not isinstance(obj, dict):
        raise TypedDataError("invalid-value", "%s: object expected for %s" % (where, t))
    names = [m["name"] for m in types[t]]
    missing = [n for n in names if n not in obj]
    extra = [k for k in obj if k not in names]
    if missing:
        raise TypedDataError("missing-field", "%s.%s" % (where, missing[0]))
    if extra:
        raise TypedDataError("extra-field", "%s.%s" % (where, extra[0]))
    return L([enc(types, m["type"], obj[m["name"]], "%s.%s" % (where, m["name"]), trace) for m in types[t]])


def hash_struct(types, t, obj, where="message", trace=None):
    trace = [] if trace is None else trace
    data = encode_data_value(types, t, obj, where, trace)
    ser = serialise_data(data)
    h = blake2b_256(type_hash(types, t) + ser)
    trace.append({"kind": "struct", "type": t, "path": where, "data": data, "encoded": ser.hex(), "hash": h.hex()})
    return h


def validate_typed_data(td):
    if not isinstance(td, dict) or set(td) != {"types", "primaryType", "domain", "message"}:
        raise TypedDataError("malformed-typed-data", "exactly types, primaryType, domain, message are required")
    validate_types(td["types"])
    pt = td["primaryType"]
    if not isinstance(pt, str) or pt not in td["types"]:
        raise TypedDataError("unknown-primary-type", repr(pt))
    if pt == DOMAIN_TYPE:
        raise TypedDataError("unknown-primary-type", "primaryType must not be CardanoDomain")


def signable_message(td, trace=None):
    trace = [] if trace is None else trace
    validate_typed_data(td)
    ds = hash_struct(td["types"], DOMAIN_TYPE, td["domain"], "domain", trace)
    # Values are well-formed at this point; mainnet is the only network with networkId 1.
    net_id = _int_value(td["domain"]["networkId"], True, "domain.networkId")
    magic = _int_value(td["domain"]["networkMagic"], True, "domain.networkMagic")
    if (magic == MAINNET_MAGIC) != (net_id == 1):
        raise TypedDataError("inconsistent-network", "networkId %d with networkMagic %d" % (net_id, magic))
    mh = hash_struct(td["types"], td["primaryType"], td["message"], "message", trace)
    return MAGIC + ds + mh, ds, mh


# ---------------------------------------------------------------------------
# Test vectors
# ---------------------------------------------------------------------------

# RFC 8032 section 7.1 TEST 1 and TEST 2 secret keys: public, test-only keys.
KEYS = {
    "alice": bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"),
    "bob": bytes.fromhex("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb"),
}
PKH = {k: blake2b_224(ed25519_public_key(s)) for k, s in KEYS.items()}
EXAMPLE_SCRIPT = blake2b_224(b"example validator")
EXAMPLE_POLICY = blake2b_224(b"example policy")


def enterprise(name, mainnet):
    return bech32_encode("addr" if mainnet else "addr_test", bytes([0x61 if mainnet else 0x60]) + PKH[name])


def base(pay, stake, mainnet):
    return bech32_encode("addr" if mainnet else "addr_test", bytes([0x01 if mainnet else 0x00]) + PKH[pay] + PKH[stake])


DOMAIN_ALL = [{"name": n, "type": t} for n, t in DOMAIN_FIELDS]


def m(*pairs):
    return [{"name": n, "type": t} for t, n in (p.split(" ") for p in pairs)]


VALID = [
    {
        "name": "mail",
        "description": "The EIP-712 'Mail' example on mainnet, with a four-field domain.",
        "signer": "alice",
        "typedData": {
            "types": {
                "CardanoDomain": m("string name", "string version", "uint networkId", "uint networkMagic",
                                   "scripthash verifyingScriptHash"),
                "Person": m("string name", "address wallet"),
                "Mail": m("Person from", "Person to", "string contents"),
            },
            "primaryType": "Mail",
            "domain": {
                "name": "Ada Mail",
                "version": "1",
                "networkId": 1,
                "networkMagic": MAINNET_MAGIC,
                "verifyingScriptHash": EXAMPLE_SCRIPT.hex(),
            },
            "message": {
                "from": {"name": "Alice", "wallet": enterprise("alice", True)},
                "to": {"name": "Bob", "wallet": enterprise("bob", True)},
                "contents": "Hello, Bob!",
            },
        },
    },
    {
        "name": "order",
        "description": "Every domain field and every atomic type on preprod: big integers "
                       "(CBOR tags 2/3), a byte string over 64 bytes (chunked), nested and empty arrays, "
                       "a fixed-length array, non-ASCII text, utxoref, and a base address.",
        "signer": "alice",
        "typedData": {
            "types": {
                "CardanoDomain": DOMAIN_ALL,
                "Asset": m("policyid policy", "assetname name", "uint quantity"),
                "Order": m(
                    "address maker", "Asset[] give", "Asset want", "lovelace fee", "posixtime expiry",
                    "slot validUntil", "uint nonce", "bool partial", "utxoref[] inputs", "int delta",
                    "uint[][] tiers", "bytes4[2] tags", "bytes blob", "string note",
                    "pubkeyhash beneficiary", "txid parent"),
            },
            "primaryType": "Order",
            "domain": {
                "name": "Example DEX",
                "version": "2",
                "networkId": 0,
                "networkMagic": 1,
                "verifyingScriptHash": EXAMPLE_SCRIPT.hex(),
                "verifyingAddress": bech32_encode("addr_test", b"\x70" + EXAMPLE_SCRIPT),
                "anchorUtxo": {"txId": blake2b_256(b"genesis").hex(), "index": 0},
                "policyId": EXAMPLE_POLICY.hex(),
                "salt": blake2b_256(b"salt").hex(),
            },
            "message": {
                "maker": base("alice", "bob", False),
                "give": [
                    {"policy": EXAMPLE_POLICY.hex(), "name": b"TOKEN".hex(), "quantity": str(2**64)},
                    {"policy": EXAMPLE_POLICY.hex(), "name": "", "quantity": 1},
                ],
                "want": {"policy": blake2b_224(b"other policy").hex(), "name": b"\xff\x00".hex(), "quantity": "18446744073709551615"},
                "fee": 2000000,
                "expiry": 1767225600000,
                "validUntil": 123456789,
                "nonce": 0,
                "partial": True,
                "inputs": [
                    {"txId": blake2b_256(b"tx1").hex(), "index": 1},
                    {"txId": blake2b_256(b"tx2").hex(), "index": 300},
                ],
                "delta": "-18446744073709551617",
                "tiers": [[1, 2], [], [3]],
                "tags": ["cafebabe", "00000000"],
                "blob": bytes(range(100)).hex(),
                "note": "Ünïcødé ✓ 🚀",
                "beneficiary": PKH["bob"].hex(),
                "parent": blake2b_256(b"parent").hex(),
            },
        },
    },
    {
        "name": "login",
        "description": "Minimal domain (only the three required fields) on preview.",
        "signer": "bob",
        "typedData": {
            "types": {
                "CardanoDomain": m("string name", "uint networkId", "uint networkMagic"),
                "Login": m("string challenge", "posixtime issuedAt", "address account"),
            },
            "primaryType": "Login",
            "domain": {"name": "example.com", "networkId": 0, "networkMagic": 2},
            "message": {"challenge": "4f2c9b1e", "issuedAt": 1767225600000, "account": enterprise("bob", False)},
        },
    },
    {
        "name": "recursive",
        "description": "A self-referencing struct type (tree-shaped data).",
        "signer": "bob",
        "typedData": {
            "types": {
                "CardanoDomain": m("string name", "string version", "uint networkId", "uint networkMagic"),
                "Category": m("string label", "Category[] children"),
            },
            "primaryType": "Category",
            "domain": {"name": "Taxonomy", "version": "1", "networkId": 1, "networkMagic": MAINNET_MAGIC},
            "message": {
                "label": "root",
                "children": [
                    {"label": "a", "children": []},
                    {"label": "b", "children": [{"label": "b1", "children": []}]},
                ],
            },
        },
    },
]


# CIP-19 test vectors: the Byron address Ae2tdPwUPEZFRbyhz3cpfC2CumGzNkFBN2L42rcUc2yjQpEkxDbkPodpMAi (raw bytes)
# and the mainnet pointer address addr1gx2fxv2umyhttkxyxp8x0dlpdt3k6cwng5pxj3jhsydzer5pnz75xxcrzqf96k.
BYRON_ADDRESS_HEX = "82d818582183581cba970ad36654d8dd8f74274b733452ddeab9a62a397746be3c42ccdda0001a9026da5b"
CIP19_POINTER = bytes.fromhex("419493315cd92eb5d8c4304e67b7e16ae36d61d34502694657811a2c8e8198bd431b03")


def _mutate(fn):
    td = copy.deepcopy(VALID[0]["typedData"])
    fn(td)
    return td


INVALID = [
    ("unknown-type", "A member uses an undefined type token.",
     lambda td: td["types"]["Mail"].__setitem__(2, {"name": "contents", "type": "uint256"})),
    ("missing-field", "The message omits a declared member.",
     lambda td: td["message"].pop("contents")),
    ("extra-field", "The message carries an undeclared member.",
     lambda td: td["message"].__setitem__("cc", "Carol")),
    ("unknown-primary-type", "primaryType names an undefined struct.",
     lambda td: td.__setitem__("primaryType", "Letter")),
    ("unknown-primary-type", "primaryType must not be CardanoDomain.",
     lambda td: td.__setitem__("primaryType", "CardanoDomain")),
    ("invalid-domain-type", "CardanoDomain fields out of canonical order.",
     lambda td: td["types"]["CardanoDomain"].reverse()),
    ("invalid-domain-type", "CardanoDomain without the required networkId.",
     lambda td: (td["types"]["CardanoDomain"].pop(2), td["domain"].pop("networkId"))),
    ("invalid-domain-type", "CardanoDomain field with a non-canonical type.",
     lambda td: td["types"]["CardanoDomain"].__setitem__(2, {"name": "networkId", "type": "int"})),
    ("invalid-domain-type", "CardanoDomain without the required networkMagic.",
     lambda td: (td["types"]["CardanoDomain"].pop(3), td["domain"].pop("networkMagic"))),
    ("inconsistent-network", "networkId 1 (mainnet) with the preprod networkMagic.",
     lambda td: td["domain"].__setitem__("networkMagic", 1)),
    ("inconsistent-network", "networkId 0 (test network) with the mainnet networkMagic.",
     lambda td: td["domain"].__setitem__("networkId", 0)),
    ("missing-domain-type", "types has no CardanoDomain entry.",
     lambda td: td["types"].pop("CardanoDomain")),
    ("reserved-type-name", "A struct is named like an atomic type.",
     lambda td: td["types"].__setitem__("address", [{"name": "x", "type": "bytes"}])),
    ("duplicate-member", "A struct declares the same member name twice.",
     lambda td: td["types"]["Person"].append({"name": "name", "type": "string"})),
    ("invalid-value", "scripthash value is not 28 bytes.",
     lambda td: td["domain"].__setitem__("verifyingScriptHash", "c0ffee")),
    ("invalid-value", "bool given as an integer.",
     lambda td: (td["types"]["Mail"].append({"name": "urgent", "type": "bool"}), td["message"].__setitem__("urgent", 1))),
    ("invalid-value", "Integer beyond 2^53-1 given as a JSON number.",
     lambda td: td["domain"].__setitem__("networkId", 2**53)),
    ("invalid-value", "Negative value for uint.",
     lambda td: td["domain"].__setitem__("networkId", -1)),
    ("invalid-value", "Non-integer JSON number.",
     lambda td: td["domain"].__setitem__("networkId", 1.5)),
    ("invalid-value", "Address with a bad bech32 checksum.",
     lambda td: td["message"]["to"].__setitem__("wallet", td["message"]["to"]["wallet"][:-1] + ("q" if td["message"]["to"]["wallet"][-1] != "q" else "p"))),
    ("invalid-value", "Address with the stake prefix on a payment (enterprise) address.",
     lambda td: td["message"]["to"].__setitem__("wallet", bech32_encode("stake", b"\x61" + PKH["bob"]))),
    ("invalid-value", "Address whose mainnet prefix contradicts its testnet header.",
     lambda td: td["message"]["to"].__setitem__("wallet", bech32_encode("addr", b"\x60" + PKH["bob"]))),
    ("invalid-value", "Byron address (the CIP-19 Byron test vector, in hex).",
     lambda td: td["message"]["to"].__setitem__("wallet", BYRON_ADDRESS_HEX)),
    ("invalid-value", "Pointer address with bytes after the three pointer numbers.",
     lambda td: td["message"]["to"].__setitem__("wallet", (CIP19_POINTER + b"\x00").hex())),
    ("invalid-value", "Fixed-length array with the wrong number of elements.",
     lambda td: (td["types"]["Mail"].append({"name": "cc", "type": "Person[2]"}), td["message"].__setitem__("cc", []))),
    ("malformed-typed-data", "Unknown top-level member.",
     lambda td: td.__setitem__("profile", "A")),
]


def _data_json(d):
    """Plutus Data in cardano-cli's detailed JSON schema (used by the cross-check)."""
    if isinstance(d, I):
        return {"int": d.v}
    if isinstance(d, B):
        return {"bytes": d.v.hex()}
    if isinstance(d, L):
        return {"list": [_data_json(x) for x in d.v]}
    return {"constructor": d.tag, "fields": [_data_json(x) for x in d.fields]}


def domain_separation_examples():
    """Same message, different domains: shows how network and instance change the signed bytes."""
    base_td = VALID[0]["typedData"]
    out = []
    for net, (nid, magic) in NETWORKS.items():
        td = copy.deepcopy(base_td)
        td["domain"].update(networkId=nid, networkMagic=magic)
        msg, ds, mh = signable_message(td)
        out.append({"label": "mail on " + net, "domain": td["domain"], "domainSeparator": ds.hex(),
                    "messageHash": mh.hex(), "signableMessage": msg.hex()})
    for i in (0, 1):
        td = copy.deepcopy(base_td)
        td["types"]["CardanoDomain"].append({"name": "anchorUtxo", "type": "utxoref"})
        td["domain"]["anchorUtxo"] = {"txId": blake2b_256(b"instance").hex(), "index": i}
        msg, ds, mh = signable_message(td)
        out.append({"label": "mail on mainnet, protocol instance anchored at output #%d" % i, "domain": td["domain"],
                    "domainSeparator": ds.hex(), "messageHash": mh.hex(), "signableMessage": msg.hex()})
    return out


def build():
    # Self-checks against published values.
    assert ed25519_sign(KEYS["alice"], b"").hex() == (
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    ), "Ed25519 does not match RFC 8032 TEST 1"
    cip19_pkh = bytes.fromhex("9493315cd92eb5d8c4304e67b7e16ae36d61d34502694657811a2c8e")
    assert bech32_encode("addr", b"\x61" + cip19_pkh) == "addr1vx2fxv2umyhttkxyxp8x0dlpdt3k6cwng5pxj3jhsydzers66hrl8", \
        "bech32 does not match CIP-19 test vector"
    assert _address_value("addr1gx2fxv2umyhttkxyxp8x0dlpdt3k6cwng5pxj3jhsydzer5pnz75xxcrzqf96k", "x") == CIP19_POINTER, \
        "pointer address does not match CIP-19 test vector"

    out = {
        "standard": "CIP-0214: Typed Structured Data Hashing and Signing",
        "version": VERSION,
        "magic": MAGIC.hex(),
        "notes": "Keys are the public RFC 8032 section 7.1 TEST 1/2 secret keys. Never use them for real funds. "
                 "'trace' lists every hashStruct and array hash in evaluation order; 'encoded' is the "
                 "serialiseData output hashed at that step (for structs, the typeHash is prepended before hashing).",
        "keys": {
            k: {"secretKey": s.hex(), "publicKey": ed25519_public_key(s).hex(), "keyHash": PKH[k].hex()}
            for k, s in KEYS.items()
        },
        "valid": [],
        "invalid": [],
        "domainSeparationExamples": domain_separation_examples(),
    }
    for v in VALID:
        td = v["typedData"]
        trace = []
        msg, ds, mh = signable_message(td, trace)
        types = td["types"]
        used = [DOMAIN_TYPE, td["primaryType"]] + [t for t in struct_dependencies(types, td["primaryType"])]
        out["valid"].append({
            "name": v["name"],
            "description": v["description"],
            "typedData": td,
            "signer": v["signer"],
            "expected": {
                "encodeType": {t: encode_type(types, t) for t in used},
                "typeHash": {t: type_hash(types, t).hex() for t in used},
                "trace": [{k: x[k] for k in ("kind", "type", "path", "encoded", "hash")} for x in trace],
                "domainSeparator": ds.hex(),
                "messageHash": mh.hex(),
                "signableMessage": msg.hex(),
                "signature": ed25519_sign(KEYS[v["signer"]], msg).hex(),
            },
        })
    for code, desc, fn in INVALID:
        td = _mutate(fn)
        try:
            signable_message(td)
        except TypedDataError as e:
            assert e.code == code, "%s: expected %s, got %s" % (desc, code, e)
        else:
            raise AssertionError("accepted invalid typed data: " + desc)
        out["invalid"].append({"description": desc, "error": code, "typedData": td})
    return out


def main():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors.json")
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        with open(path, encoding="utf-8") as f:
            if f.read() != text:
                sys.exit("vectors.json is out of date; run generate.py")
        print("vectors.json is up to date")
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", path)


if __name__ == "__main__":
    main()

"""
QR Code & Cryptographic Stamp — PINT AE Compliant
====================================================
Implements:
  1. TLV (Tag-Length-Value) encoding per ZATCA/FTA Phase 2 spec
  2. ECDSA-P256 digital signature (cryptographic stamp)
  3. Pure Python QR code generation (no external qrcode lib)
  4. Base64 QR data for embedding in invoices & UBL XML

TLV Tags (aligned with GCC e-invoicing standard):
  Tag 1: Seller Name
  Tag 2: Seller TRN (VAT Registration Number)
  Tag 3: Invoice Timestamp (ISO 8601)
  Tag 4: Invoice Total (with VAT)
  Tag 5: VAT Amount
  Tag 6: XML Hash (SHA-256)
  Tag 7: ECDSA Signature
  Tag 8: Public Key (for verification)

The QR contains a Base64-encoded TLV payload that can be decoded
by any FTA-compliant reader to verify invoice authenticity.
"""
import base64
import hashlib
import hmac
import struct
import json
import io
import math
from datetime import datetime, timezone
from decimal import Decimal
from dataclasses import dataclass, field
from typing import Optional

# Crypto imports
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
from cryptography.hazmat.backends import default_backend


# ============================================================
# TLV ENCODER
# ============================================================

def tlv_encode(tag: int, value: str) -> bytes:
    """Encode a single Tag-Length-Value element."""
    val_bytes = value.encode("utf-8")
    length = len(val_bytes)
    if length > 255:
        # Extended length: use 2-byte length
        return struct.pack("!BH", tag, length) + val_bytes
    return struct.pack("!BB", tag, length) + val_bytes


def tlv_encode_bytes(tag: int, value: bytes) -> bytes:
    """Encode TLV with raw bytes value (for signature/key)."""
    length = len(value)
    if length > 255:
        return struct.pack("!BH", tag, length) + value
    return struct.pack("!BB", tag, length) + value


def tlv_decode(data: bytes) -> list[tuple[int, bytes]]:
    """Decode TLV payload back into tag-value pairs."""
    result = []
    i = 0
    while i < len(data):
        if i + 1 >= len(data):
            break
        tag = data[i]
        i += 1
        length = data[i]
        i += 1
        # Extended length: encoder uses struct.pack("!BH") for > 255
        # which writes tag (1 byte) + length (2 bytes big-endian)
        # We detect this by checking if remaining data is shorter than length
        # and re-reading as 2-byte length
        if i + length > len(data) and i + 1 <= len(data):
            # Re-read as 2-byte length: first byte was high byte
            length = (length << 8) | data[i]
            i += 1
        value = data[i:i + length]
        result.append((tag, value))
        i += length
    return result


@dataclass
class QRPayload:
    """Data to encode in the QR code TLV payload."""
    seller_name: str
    seller_trn: str
    timestamp: str  # ISO 8601
    total_amount: str  # Including VAT
    vat_amount: str
    xml_hash: Optional[str] = None
    signature: Optional[bytes] = None
    public_key: Optional[bytes] = None

    def encode(self) -> bytes:
        """Encode all fields as TLV."""
        payload = b""
        payload += tlv_encode(1, self.seller_name)
        payload += tlv_encode(2, self.seller_trn)
        payload += tlv_encode(3, self.timestamp)
        payload += tlv_encode(4, self.total_amount)
        payload += tlv_encode(5, self.vat_amount)
        if self.xml_hash:
            payload += tlv_encode(6, self.xml_hash)
        if self.signature:
            payload += tlv_encode_bytes(7, self.signature)
        if self.public_key:
            payload += tlv_encode_bytes(8, self.public_key)
        return payload

    def to_base64(self) -> str:
        """Encode TLV payload as Base64 string (for QR content)."""
        return base64.b64encode(self.encode()).decode("ascii")

    @classmethod
    def from_base64(cls, b64: str) -> "QRPayload":
        """Decode Base64 TLV payload back into QRPayload."""
        data = base64.b64decode(b64)
        tags = tlv_decode(data)
        tag_map = {t: v for t, v in tags}
        return cls(
            seller_name=tag_map.get(1, b"").decode("utf-8"),
            seller_trn=tag_map.get(2, b"").decode("utf-8"),
            timestamp=tag_map.get(3, b"").decode("utf-8"),
            total_amount=tag_map.get(4, b"").decode("utf-8"),
            vat_amount=tag_map.get(5, b"").decode("utf-8"),
            xml_hash=tag_map.get(6, b"").decode("utf-8") or None,
            signature=tag_map.get(7),
            public_key=tag_map.get(8),
        )


# ============================================================
# ECDSA DIGITAL SIGNATURE
# ============================================================

class InvoiceSigner:
    """
    ECDSA-P256 signer for invoice cryptographic stamps.
    
    In production, the private key comes from an HSM or secure key vault.
    For development/testing, keys are generated in-memory.
    """

    def __init__(self, private_key=None):
        if private_key:
            self._private_key = private_key
        else:
            self._private_key = ec.generate_private_key(ec.SECP256R1(), default_backend())
        self._public_key = self._private_key.public_key()

    @classmethod
    def from_pem(cls, pem_data: bytes, password: Optional[bytes] = None) -> "InvoiceSigner":
        """Load signer from PEM-encoded private key."""
        pk = serialization.load_pem_private_key(pem_data, password=password, backend=default_backend())
        return cls(private_key=pk)

    def sign(self, data: bytes) -> bytes:
        """Sign data with ECDSA-P256-SHA256. Returns DER-encoded signature."""
        return self._private_key.sign(data, ec.ECDSA(hashes.SHA256()))

    def verify(self, data: bytes, signature: bytes) -> bool:
        """Verify a signature. Returns True if valid."""
        try:
            self._public_key.verify(signature, data, ec.ECDSA(hashes.SHA256()))
            return True
        except Exception:
            return False

    def sign_invoice_hash(self, xml_hash: str) -> bytes:
        """Sign an invoice XML hash."""
        return self.sign(bytes.fromhex(xml_hash))

    def get_public_key_der(self) -> bytes:
        """Get public key as DER-encoded bytes (for QR tag 8)."""
        return self._public_key.public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    def get_public_key_pem(self) -> bytes:
        """Get public key as PEM string."""
        return self._public_key.public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    def get_private_key_pem(self) -> bytes:
        """Export private key as PEM (for secure storage)."""
        return self._private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )


# ============================================================
# PURE PYTHON QR CODE GENERATOR
# ============================================================
# Minimal QR encoder — supports alphanumeric and byte mode
# Generates Version 1-10 QR codes sufficient for TLV payloads

# Error correction levels
EC_L, EC_M, EC_Q, EC_H = 0, 1, 2, 3

# Data capacity (bytes) per version at EC_M
_CAPACITY = {
    1: 14, 2: 26, 3: 42, 4: 62, 5: 84, 6: 106, 7: 122,
    8: 152, 9: 180, 10: 213, 11: 251, 12: 287, 13: 331,
    14: 362, 15: 412, 16: 450, 17: 504, 18: 560, 19: 624, 20: 666,
}

# EC codewords per block for EC_M
_EC_CODEWORDS = {
    1: 10, 2: 16, 3: 26, 4: 18, 3: 26, 4: 18, 5: 24, 6: 16,
    7: 18, 8: 22, 9: 22, 10: 26, 11: 30, 12: 22, 13: 22,
    14: 24, 15: 24, 16: 28, 17: 28, 18: 26, 19: 26, 20: 26,
}

# Number of blocks for EC_M
_NUM_BLOCKS = {
    1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 2, 10: 4,
    11: 4, 12: 4, 13: 4, 14: 4, 15: 4, 16: 4, 17: 4, 18: 4, 19: 4, 20: 4,
}


def _select_version(data_len: int) -> int:
    """Select smallest QR version that fits the data."""
    for ver, cap in sorted(_CAPACITY.items()):
        if data_len <= cap:
            return ver
    raise ValueError(f"Data too large for QR code: {data_len} bytes (max ~666)")


def _gf256_mul(a: int, b: int) -> int:
    """Multiply in GF(256) with polynomial 0x11D."""
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        carry = a & 0x80
        a = (a << 1) & 0xFF
        if carry:
            a ^= 0x1D
        b >>= 1
    return r


def _make_generator(n: int) -> list[int]:
    """Build Reed-Solomon generator polynomial of degree n."""
    gen = [1]
    for i in range(n):
        new_gen = [0] * (len(gen) + 1)
        a_pow = 1
        for _ in range(i):
            a_pow = _gf256_mul(a_pow, 2)
        for j in range(len(gen)):
            new_gen[j] ^= gen[j]
            new_gen[j + 1] ^= _gf256_mul(gen[j], a_pow)
        gen = new_gen
    return gen


def _reed_solomon(data: list[int], num_ec: int) -> list[int]:
    """Compute Reed-Solomon error correction codewords."""
    gen = _make_generator(num_ec)
    pad = [0] * num_ec
    msg = data + pad
    for i in range(len(data)):
        coef = msg[i]
        if coef != 0:
            for j in range(len(gen)):
                msg[i + j] ^= _gf256_mul(gen[j], coef)
    return msg[len(data):]


def generate_qr_matrix(data: bytes, ec_level: int = EC_M) -> list[list[int]]:
    """
    Generate a QR code matrix (2D list of 0/1) from raw bytes.
    Uses byte mode encoding.
    Returns the module matrix where 1 = black, 0 = white.
    """
    version = _select_version(len(data))
    size = 17 + version * 4

    # Encode data in byte mode
    bits = []
    bits.extend([0, 1, 0, 0])  # Mode: byte

    # Character count indicator length depends on version
    cc_bits = 8 if version <= 9 else 16
    for i in range(cc_bits - 1, -1, -1):
        bits.append((len(data) >> i) & 1)

    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)

    # Terminator
    total_data_bits = _CAPACITY[version] * 8
    term_len = min(4, total_data_bits - len(bits))
    bits.extend([0] * term_len)

    # Pad to byte boundary
    while len(bits) % 8 != 0:
        bits.append(0)

    # Pad bytes to fill capacity
    pad_bytes = [0xEC, 0x11]
    idx = 0
    while len(bits) < total_data_bits:
        for bit_pos in range(7, -1, -1):
            bits.append((pad_bytes[idx % 2] >> bit_pos) & 1)
        idx += 1

    bits = bits[:total_data_bits]

    # Convert to bytes
    data_bytes = []
    for i in range(0, len(bits), 8):
        byte = 0
        for j in range(8):
            if i + j < len(bits):
                byte = (byte << 1) | bits[i + j]
            else:
                byte <<= 1
        data_bytes.append(byte)

    # Split into blocks and compute EC
    num_blocks = _NUM_BLOCKS.get(version, 1)
    ec_per_block = _EC_CODEWORDS.get(version, 10)
    block_size = len(data_bytes) // num_blocks
    remainder = len(data_bytes) % num_blocks

    blocks_data = []
    blocks_ec = []
    offset = 0
    for b in range(num_blocks):
        bs = block_size + (1 if b >= num_blocks - remainder else 0)
        block = data_bytes[offset:offset + bs]
        offset += bs
        blocks_data.append(block)
        blocks_ec.append(_reed_solomon(block, ec_per_block))

    # Interleave data + EC
    final_data = []
    max_data_len = max(len(b) for b in blocks_data)
    for i in range(max_data_len):
        for b in blocks_data:
            if i < len(b):
                final_data.append(b[i])
    for i in range(ec_per_block):
        for b in blocks_ec:
            if i < len(b):
                final_data.append(b[i])

    # Build module matrix
    matrix = [[0] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    # Place finder patterns
    def place_finder(r, c):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r + dr, c + dc
                if 0 <= rr < size and 0 <= cc < size:
                    if 0 <= dr <= 6 and 0 <= dc <= 6:
                        if (dr in (0, 6) or dc in (0, 6) or
                            (2 <= dr <= 4 and 2 <= dc <= 4)):
                            matrix[rr][cc] = 1
                        else:
                            matrix[rr][cc] = 0
                    else:
                        matrix[rr][cc] = 0
                    reserved[rr][cc] = True

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Timing patterns
    for i in range(8, size - 8):
        matrix[6][i] = 1 if i % 2 == 0 else 0
        matrix[i][6] = 1 if i % 2 == 0 else 0
        reserved[6][i] = True
        reserved[i][6] = True

    # Reserve format info areas
    for i in range(9):
        reserved[8][i] = True
        reserved[i][8] = True
        if i < 8:
            reserved[8][size - 1 - i] = True
            reserved[size - 1 - i][8] = True

    # Dark module
    matrix[size - 8][8] = 1
    reserved[size - 8][8] = True

    # Place data bits
    all_bits = []
    for byte in final_data:
        for i in range(7, -1, -1):
            all_bits.append((byte >> i) & 1)

    bit_idx = 0
    col = size - 1
    going_up = True

    while col >= 0:
        if col == 6:
            col -= 1
            continue

        for row_range in (range(size - 1, -1, -1) if going_up else range(size)):
            for dc in (0, -1):
                c = col + dc
                if 0 <= c < size and not reserved[row_range][c]:
                    if bit_idx < len(all_bits):
                        matrix[row_range][c] = all_bits[bit_idx]
                        bit_idx += 1

        going_up = not going_up
        col -= 2

    # Apply mask (mask 0: (r + c) % 2 == 0)
    for r in range(size):
        for c in range(size):
            if not reserved[r][c] and (r + c) % 2 == 0:
                matrix[r][c] ^= 1

    return matrix


def matrix_to_svg(matrix: list[list[int]], module_size: int = 4, quiet_zone: int = 4) -> str:
    """Convert QR matrix to SVG string."""
    size = len(matrix)
    total = (size + quiet_zone * 2) * module_size

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" width="{total}" height="{total}">',
        f'<rect width="{total}" height="{total}" fill="white"/>',
    ]

    for r in range(size):
        for c in range(size):
            if matrix[r][c]:
                x = (c + quiet_zone) * module_size
                y = (r + quiet_zone) * module_size
                parts.append(f'<rect x="{x}" y="{y}" width="{module_size}" height="{module_size}" fill="black"/>')

    parts.append("</svg>")
    return "\n".join(parts)


def matrix_to_text(matrix: list[list[int]]) -> str:
    """Convert QR matrix to text (for terminal display)."""
    lines = []
    for row in matrix:
        line = ""
        for cell in row:
            line += "██" if cell else "  "
        lines.append(line)
    return "\n".join(lines)


# ============================================================
# ORCHESTRATOR — Full Invoice Stamp Pipeline
# ============================================================

@dataclass
class StampResult:
    """Complete output of the stamping pipeline."""
    qr_base64: str           # Base64-encoded TLV payload (QR content)
    qr_svg: str              # SVG rendering of QR code
    crypto_stamp: str         # SHA-256 hex of signed payload
    signature_hex: str        # ECDSA signature as hex
    public_key_der_b64: str   # Public key for verification
    xml_hash: str             # Hash of UBL XML that was signed
    tlv_payload_b64: str      # Raw TLV payload
    verified: bool            # Self-verification result


def stamp_invoice(
    seller_name: str,
    seller_trn: str,
    total_amount: Decimal,
    vat_amount: Decimal,
    xml_hash: str,
    signer: Optional[InvoiceSigner] = None,
    timestamp: Optional[str] = None,
) -> StampResult:
    """
    Full stamping pipeline:
    1. Build TLV payload
    2. Sign XML hash with ECDSA
    3. Embed signature + public key in TLV
    4. Generate QR code
    5. Self-verify
    
    Args:
        seller_name: Seller legal name
        seller_trn: 15-digit TRN
        total_amount: Invoice total incl. VAT
        vat_amount: Total VAT
        xml_hash: SHA-256 hex of UBL XML
        signer: ECDSA signer (creates ephemeral if None)
        timestamp: ISO 8601 timestamp (auto-generated if None)
    
    Returns:
        StampResult with QR data, SVG, signature, and verification
    """
    if signer is None:
        signer = InvoiceSigner()

    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()

    # Step 1: Sign the XML hash
    signature = signer.sign_invoice_hash(xml_hash)
    public_key_der = signer.get_public_key_der()

    # Step 2: Build TLV payload
    qr_payload = QRPayload(
        seller_name=seller_name,
        seller_trn=seller_trn,
        timestamp=timestamp,
        total_amount=str(total_amount),
        vat_amount=str(vat_amount),
        xml_hash=xml_hash,
        signature=signature,
        public_key=public_key_der,
    )

    tlv_bytes = qr_payload.encode()
    tlv_b64 = base64.b64encode(tlv_bytes).decode("ascii")

    # Step 3: Generate QR code from Base64 TLV
    qr_matrix = generate_qr_matrix(tlv_b64.encode("ascii"))
    qr_svg = matrix_to_svg(qr_matrix)

    # Step 4: Crypto stamp = SHA-256 of the signed TLV payload
    crypto_stamp = hashlib.sha256(tlv_bytes).hexdigest()

    # Step 5: Self-verify
    verified = signer.verify(bytes.fromhex(xml_hash), signature)

    return StampResult(
        qr_base64=tlv_b64,
        qr_svg=qr_svg,
        crypto_stamp=crypto_stamp,
        signature_hex=signature.hex(),
        public_key_der_b64=base64.b64encode(public_key_der).decode("ascii"),
        xml_hash=xml_hash,
        tlv_payload_b64=tlv_b64,
        verified=verified,
    )


# ============================================================
# CONVENIENCE: ORM Integration
# ============================================================

def stamp_invoice_from_orm(invoice, xml: str, tenant_name: str = "Aarama Ventures LLP",
                           tenant_trn: str = "100234567890003",
                           signer: Optional[InvoiceSigner] = None) -> StampResult:
    """
    Stamp an ORM invoice with QR and crypto signature.
    Updates invoice.qr_code_data and invoice.crypto_stamp in place.
    
    Returns StampResult for further use.
    """
    xml_hash = hashlib.sha256(xml.encode("utf-8")).hexdigest()

    result = stamp_invoice(
        seller_name=tenant_name,
        seller_trn=tenant_trn,
        total_amount=invoice.total_amount,
        vat_amount=invoice.total_vat,
        xml_hash=xml_hash,
        signer=signer,
    )

    # Update ORM fields
    invoice.qr_code_data = result.qr_base64
    invoice.crypto_stamp = result.crypto_stamp

    return result

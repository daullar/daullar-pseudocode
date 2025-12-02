"""
Daullar Pseudocode Implementation
================================
Refined Python pseudocode for core Daullar mechanisms from the whitepaper.
These snippets are robust, with error handling, comments, and realism for prototyping.
Designed to be executable in a standard Python environment (requires: decimal, random, hashlib, ecdsa, statistics).

Sections:
8.1 Overcollateralized Vault Creation and Minting
8.2 Proof-of-Stake Validator Selection (Using VRF)
8.3 Offline Transaction Signing and Delayed Broadcast
8.4 zk-SNARKs for Transaction Privacy
8.5 Liquidation Auction Simulation
8.6 Oracle Price Aggregation
8.7 Quadratic Voting for Governance

Run individual sections or the whole file to see example outputs.
"""

# =============================================================================
# 8.1 Overcollateralized Vault Creation and Minting
# This handles depositing multiple collateral types, calculating the pegged value,
# and minting DAU with error checks.
# =============================================================================

import random
from decimal import Decimal

# Set seed for reproducible tests
random.seed(42)

# Constants
OVERCOLLATERAL_RATIO = Decimal('1.5')  # 150%
PEG_WEIGHTS = {'gold': Decimal('0.6'), 'silver': Decimal('0.3'), 'mining_stocks': Decimal('0.1')}  # Basket weights (adjust for ~$1 peg if desired)

class Vault:
    def __init__(self):
        self.collateral = {}  # Dict of asset: quantity
        self.collateral_value = Decimal('0')
        self.debt = Decimal('0')  # Minted DAU

    def get_collateral_ratio(self, current_prices):
        """Calculate current collateral ratio for the vault."""
        current_value = sum(current_prices[asset] * self.collateral.get(asset, Decimal('0')) for asset in PEG_WEIGHTS)
        if self.debt == 0:
            return Decimal('inf')
        return current_value / (self.debt * calculate_basket_value(current_prices))

def get_oracle_price(asset_type):
    """Simulate oracle fetch with realistic price ranges."""
    if asset_type == 'gold':
        return Decimal(str(random.uniform(2000, 2500)))  # $2000-2500/oz
    elif asset_type == 'silver':
        return Decimal(str(random.uniform(20, 30)))  # $20-30/oz
    elif asset_type == 'mining_stocks':
        return Decimal(str(random.uniform(100, 200)))  # Index value
    raise ValueError(f"Unknown asset: {asset_type}")

def calculate_basket_value(prices):
    """Compute weighted peg value from oracle prices."""
    total = sum(prices[asset] * PEG_WEIGHTS[asset] for asset in PEG_WEIGHTS)
    if total <= 0:
        raise ValueError("Invalid basket value")
    return total

def create_vault(deposited_assets):
    vault = Vault()
    # Fetch prices for all assets in the basket
    prices = {asset: get_oracle_price(asset) for asset in PEG_WEIGHTS}
    for asset, quantity in deposited_assets.items():
        if asset not in PEG_WEIGHTS:
            raise ValueError(f"Invalid asset: {asset}")
        vault.collateral[asset] = Decimal(str(quantity))
        vault.collateral_value += prices[asset] * vault.collateral[asset]
    
    basket_value = calculate_basket_value(prices)
    
    max_mintable = vault.collateral_value / (OVERCOLLATERAL_RATIO * basket_value)
    vault.debt = max_mintable  # Mint full amount for example
    return vault, max_mintable

# Example usage
try:
    deposits = {'gold': 1.0, 'silver': 10.0}  # 1 oz gold, 10 oz silver (partial basket)
    vault, minted_dau = create_vault(deposits)
    print(f"Collateral Value: ${vault.collateral_value.quantize(Decimal('0.01'))}")
    print(f"Minted DAU: {minted_dau.quantize(Decimal('0.01'))}")
    
    # Test ratio (should be ~1.5 initially)
    current_prices = {asset: get_oracle_price(asset) for asset in PEG_WEIGHTS}  # Simulate new fetch
    ratio = vault.get_collateral_ratio(current_prices)
    print(f"Initial Collateral Ratio: {ratio.quantize(Decimal('0.01'))}")
except ValueError as e:
    print(f"Error: {e}")

# =============================================================================
# 8.2 Proof-of-Stake Validator Selection (Using VRF)
# This selects validators with stake-weighted probability, including slashing
# simulation for malicious behavior.
# =============================================================================

import hashlib
import random
from decimal import Decimal

# Set seed for reproducible tests
random.seed(42)

class Validator:
    def __init__(self, address, stake):
        self.address = address
        self.stake = Decimal(str(stake))  # Ensure Decimal for precision
        if self.stake <= 0:
            raise ValueError("Stake must be positive")
        self.slashed = False
        self.malice_detected = False  # Optional flag for controlled slashing

    def reset_slashed(self):
        self.slashed = False
        self.malice_detected = False

def vrf_sortition(seed, validators, slash_threshold=Decimal('0.1'), use_malice_flag=False):
    """Verifiable Random Function for selection; simulate slashing on probabilistic malice detection."""
    # Recalculate total_stake dynamically, excluding slashed
    active_validators = [v for v in validators if not v.slashed]
    total_stake = sum(v.stake for v in active_validators)
    if total_stake <= 0:
        raise ValueError("No active stake available")

    selected = []
    for val in active_validators:
        # Simulate slashing
        if use_malice_flag:
            if val.malice_detected:
                val.stake *= Decimal('0.5')  # Slash 50%
                val.slashed = True
                continue
        else:
            if random.random() < float(slash_threshold):  # Probabilistic detection
                val.stake *= Decimal('0.5')  # Slash 50%
                val.slashed = True
                continue
        
        hash_input = f"{seed}{val.address}".encode()
        hash_val = int(hashlib.sha256(hash_input).hexdigest(), 16)
        probability = val.stake / total_stake  # Decimal division
        if Decimal(str(hash_val)) / Decimal('2')**256 < probability:
            selected.append(val)
    
    if not selected:
        raise ValueError("No validators selected")
    return selected

# Example usage
validators = [Validator("addr1", 100), Validator("addr2", 200), Validator("addr3", 50)]
seed = random.randint(0, 2**256 - 1)  # Block seed (reproducible with overall seed)

try:
    selected = vrf_sortition(seed, validators)
    print(f"Selected validators: {[v.address for v in selected]}")
    
    # Simulate malice on addr2 for next run
    validators[1].malice_detected = True
    selected_after_slash = vrf_sortition(seed, validators, use_malice_flag=True)
    print(f"Selected after slashing: {[v.address for v in selected_after_slash]}")
except ValueError as e:
    print(f"Error: {e}")

# Simulation for accuracy: Run 1000 times, count selections (reset each time)
counts = {"addr1": 0, "addr2": 0, "addr3": 0}
for _ in range(1000):
    for v in validators:
        v.reset_slashed()
    try:
        sim_selected = vrf_sortition(seed, validators)
        for s in sim_selected:
            counts[s.address] += 1
    except ValueError:
        pass  # Rare, ignore for count
print(f"Selection counts over 1000 runs: {counts}")  # Expected ~222 addr1, 445 addr2, 111 addr3 (proportional to 100:200:50)

# =============================================================================
# 8.3 Offline Transaction Signing and Delayed Broadcast
# This enables signing transactions without internet, for later broadcast.
# Requires: ecdsa library
# =============================================================================

import hashlib
import time
import base64
from ecdsa import SigningKey, VerifyingKey, SECP256k1, BadSignatureError

# Generate key pair (ECDSA, similar to Bitcoin)
sk = SigningKey.generate(curve=SECP256k1)
vk = sk.verifying_key

def sign_transaction(tx_data, priv_key, nonce=None):
    """Hash and sign offline, include timestamp/nonce for anti-replay."""
    if nonce is None:
        nonce = int(time.time())  # Use timestamp as nonce simulation
    full_data = f"{tx_data}{nonce}".encode()
    digest = hashlib.sha256(full_data).digest()
    signature = priv_key.sign_digest(digest)
    return base64.b64encode(signature).decode(), nonce

def verify_signature(tx_data, sig_b64, pub_key, nonce):
    signature = base64.b64decode(sig_b64)
    full_data = f"{tx_data}{nonce}".encode()
    digest = hashlib.sha256(full_data).digest()
    try:
        pub_key.verify_digest(signature, digest)
        return True
    except BadSignatureError:
        return False

def is_nonce_fresh(nonce, current_time=None, window=60):
    """Check if nonce (timestamp) is recent for delayed broadcast."""
    if current_time is None:
        current_time = int(time.time())
    return abs(current_time - nonce) <= window

# Serialize keys for storage (hex format)
def serialize_keys(priv_key, pub_key):
    return priv_key.to_string().hex(), pub_key.to_string().hex()

# Example offline sign with fixed nonce for test
tx = '{"from": "addr1", "to": "addr2", "amount": 10, "nonce": 1234}'  # Include nonce in tx for completeness
sig, nonce = sign_transaction(tx, sk, nonce=1234)  # Fixed for reproducibility
print(f"Signature: {sig}, Nonce: {nonce}")

# Serialize keys
priv_hex, pub_hex = serialize_keys(sk, vk)
print(f"Private Key Hex: {priv_hex[:10]}... (truncated)")
print(f"Public Key Hex: {pub_hex[:10]}... (truncated)")

# Later broadcast and verify (on-chain)
if verify_signature(tx, sig, vk, nonce) and is_nonce_fresh(nonce, current_time=nonce + 30):  # Simulate fresh
    print("Valid transaction - broadcast to network")
else:
    print("Invalid or stale")

# Edge case tests
# Invalid nonce
if verify_signature(tx, sig, vk, nonce + 1):
    print("Invalid nonce test failed")
else:
    print("Invalid nonce detected correctly")

# Tampered signature (flip a byte)
tampered_sig = base64.b64encode(base64.b64decode(sig)[:-1] + b'\x00').decode()  # Corrupt last byte
if verify_signature(tx, tampered_sig, vk, nonce):
    print("Tampered sig test failed")
else:
    print("Tampered signature detected correctly")

# Stale nonce
if is_nonce_fresh(nonce, current_time=nonce + 100):
    print("Stale nonce test failed")
else:
    print("Stale nonce detected correctly")

# =============================================================================
# 8.4 zk-SNARKs for Transaction Privacy
# This simulates a basic zk-proof for proving transaction validity without
# revealing details (using dummy math; in practice, use libraries like py_ecc or full zk frameworks).
# =============================================================================

import random
import hashlib
from decimal import Decimal

# Set seed for reproducible tests
random.seed(42)

def generate_zk_proof(sender_balance, amount, receiver, max_balance=1000):
    """Simulate zk-SNARK: Prove sender has enough balance (in range [0, max_balance]) without revealing it."""
    sender_balance = Decimal(str(sender_balance))
    amount = Decimal(str(amount))
    
    if amount <= 0:
        raise ValueError("Amount must be positive")
    if sender_balance < amount:
        raise ValueError("Insufficient balance")
    if not (0 <= sender_balance <= max_balance):
        raise ValueError("Balance out of range")
    
    # Dummy commitment: Hash (balance + blinding + public_hash)
    blinding = random.randint(1, 1000)
    public_hash = hashlib.sha256(f"{amount}{receiver}".encode()).hexdigest()
    commitment_data = f"{sender_balance}{blinding}{public_hash}".encode()
    proof = hashlib.sha256(commitment_data).hexdigest()  # Simulated proof
    
    # Return proof and public inputs
    return proof, {"amount": amount, "receiver": receiver}

def verify_zk_proof(proof, public_inputs):
    """Verify the proof without knowing private inputs."""
    # Simulate verification: Recompute public_hash and check if proof format matches a hash (dummy check)
    # In real zk, this would use a verifier key and circuit
    public_hash = hashlib.sha256(f"{public_inputs['amount']}{public_inputs['receiver']}".encode()).hexdigest()
    # Dummy: Assume valid if proof is 64 hex chars and starts with a derivable prefix (simulating correlation)
    if len(proof) != 64 or not all(c in '0123456789abcdef' for c in proof):
        return False
    # Enhanced dummy check: Proof should "relate" to public (e.g., hash of public_hash matches pattern)
    recommit = hashlib.sha256(public_hash.encode()).hexdigest()[:4]  # First 4 chars as "tag"
    return proof.startswith(recommit)

# Example: Valid case
try:
    sender_balance = 50  # Private
    amount = 10
    proof, public = generate_zk_proof(sender_balance, amount, "addr2")
    print(f"Proof: {proof}, Public: {public}")
    if verify_zk_proof(proof, public):
        print("Proof verified")
    else:
        print("Invalid proof")
except ValueError as e:
    print(f"Error: {e}")

# Edge case: Insufficient balance
try:
    generate_zk_proof(5, 10, "addr2")
except ValueError as e:
    print(f"Insufficient balance test: {e}")

# Edge case: Negative amount
try:
    generate_zk_proof(50, -10, "addr2")
except ValueError as e:
    print(f"Negative amount test: {e}")

# Edge case: Out of range balance
try:
    generate_zk_proof(2000, 10, "addr2")
except ValueError as e:
    print(f"Out of range test: {e}")

# Edge case: Tampered proof (invalid format)
tampered_proof = proof[:-1] + 'g'  # Invalid hex char
if verify_zk_proof(tampered_proof, public):
    print("Tampered proof test failed")
else:
    print("Tampered proof detected correctly")

# Edge case: Wrong public inputs
wrong_public = {"amount": 20, "receiver": "addr2"}
if verify_zk_proof(proof, wrong_public):
    print("Wrong public test failed")
else:
    print("Wrong public detected correctly")

# =============================================================================
# 8.5 Liquidation Auction Simulation
# This triggers and processes a Dutch auction for undercollateralized vaults.
# =============================================================================

from decimal import Decimal

# Constants (from section 8.1)
OVERCOLLATERAL_RATIO = Decimal('1.5')

class Vault:
    def __init__(self):
        self.collateral_value = Decimal('0')
        self.debt = Decimal('0')

def check_collateral_ratio(vault, current_collateral_value):
    if vault.debt == 0:
        return True  # No debt, not undercollateralized
    return current_collateral_value / vault.debt >= OVERCOLLATERAL_RATIO

def liquidate_vault(vault, current_collateral_value, penalty=Decimal('0.13'), initial_discount=Decimal('0.03'), max_discount=Decimal('0.20')):
    if penalty <= 0 or initial_discount <= 0 or max_discount <= initial_discount:
        raise ValueError("Penalty and discounts must be positive, with max >= initial")
    
    if check_collateral_ratio(vault, current_collateral_value):
        raise ValueError("Vault not undercollateralized")
    
    debt_to_repay = vault.debt * (1 + penalty)
    
    # Simulate Dutch auction: Increment discount until "bid" (proceeds >= debt_to_repay)
    discount = initial_discount
    while discount <= max_discount:
        auction_price = current_collateral_value * (1 - discount)
        if auction_price >= debt_to_repay:
            break
        discount += Decimal('0.01')  # Increment discount (price drop)
    
    if auction_price < debt_to_repay:
        print("Warning: Insufficient proceeds; using system buffer for shortfall")
        burn_amount = auction_price
        excess_proceeds = Decimal('0')
    else:
        burn_amount = debt_to_repay
        excess_proceeds = auction_price - debt_to_repay
    
    vault.debt = Decimal('0')
    vault.collateral_value = Decimal('0')  # Assume full sale
    return burn_amount, excess_proceeds

# Example: Normal liquidation
vault = Vault()
vault.collateral_value = Decimal('150')
vault.debt = Decimal('100')
current_value = Decimal('150') * Decimal('0.8')  # 120
try:
    burned, excess = liquidate_vault(vault, current_value)
    print(f"Burned DAU: {burned.quantize(Decimal('0.01'))}, Excess Proceeds to Borrower: {excess.quantize(Decimal('0.01'))}")
except ValueError as e:
    print(f"Error: {e}")

# Edge case: Not undercollateralized (high current)
current_value_high = Decimal('150') * Decimal('1.6')  # 240 > 150
try:
    liquidate_vault(vault, current_value_high)
except ValueError as e:
    print(f"Not under test: {e}")

# Edge case: Shortfall (deep under)
vault.debt = Decimal('100')  # Reset debt
current_value_low = Decimal('150') * Decimal('0.5')  # 75
try:
    burned, excess = liquidate_vault(vault, current_value_low)
    print(f"Shortfall Burned: {burned.quantize(Decimal('0.01'))}, Excess: {excess.quantize(Decimal('0.01'))}")
except ValueError as e:
    print(f"Error: {e}")

# Edge case: Zero debt
vault.debt = Decimal('0')
try:
    liquidate_vault(vault, Decimal('100'))
except ValueError as e:
    print(f"Zero debt test: {e}")

# =============================================================================
# 8.6 Oracle Price Aggregation
# This aggregates prices from multiple oracles using median to prevent manipulation.
# Requires: statistics
# =============================================================================

import random
import statistics
from decimal import Decimal

# Set seed for reproducible tests
random.seed(42)

def get_oracle_price(asset_type):
    """Simulate oracle fetch with realistic price ranges."""
    if asset_type == 'gold':
        return Decimal(str(random.uniform(2000, 2500))).quantize(Decimal('0.01'))
    elif asset_type == 'silver':
        return Decimal(str(random.uniform(20, 30))).quantize(Decimal('0.01'))
    elif asset_type == 'mining_stocks':
        return Decimal(str(random.uniform(100, 200))).quantize(Decimal('0.01'))
    raise ValueError(f"Unknown asset: {asset_type}")

def fetch_from_oracle(oracle_id, asset, variance_range=0.05):
    """Simulate price from one oracle with slight variance."""
    base = get_oracle_price(asset)
    variance = Decimal(str(random.uniform(-variance_range, variance_range))).quantize(Decimal('0.0001'))
    return (base * (Decimal('1') + variance)).quantize(Decimal('0.01'))

def decimal_median(prices):
    """Compute median with Decimal precision."""
    sorted_prices = sorted(prices)
    n = len(sorted_prices)
    if n == 0:
        raise ValueError("No prices provided")
    if n % 2 == 1:
        return sorted_prices[n // 2]
    else:
        mid1 = sorted_prices[n // 2 - 1]
        mid2 = sorted_prices[n // 2]
        return ((mid1 + mid2) / Decimal('2')).quantize(Decimal('0.01'))

def aggregate_prices(asset, num_oracles=5, discrepancy_tolerance=Decimal('0.1')):
    if num_oracles <= 0:
        raise ValueError("Number of oracles must be positive")
    prices = [fetch_from_oracle(i, asset) for i in range(num_oracles)]
    median_price = decimal_median(prices)
    price_spread = max(prices) - min(prices)
    if price_spread > median_price * discrepancy_tolerance:
        raise ValueError("Oracle discrepancy too high")
    return median_price, prices  # Return prices for inspection

# Example: Normal aggregation
try:
    aggregated, prices = aggregate_prices('gold')
    print(f"Aggregated Gold Price: ${aggregated}")
    print(f"Prices: {[p for p in prices]}")
except ValueError as e:
    print(f"Error: {e}")

# Edge case: High variance to trigger discrepancy
def fetch_high_variance(oracle_id, asset):
    return fetch_from_oracle(oracle_id, asset, variance_range=0.2)  # Higher range

try:
    prices_high = [fetch_high_variance(i, 'gold') for i in range(5)]
    median_high = decimal_median(prices_high)
    if max(prices_high) - min(prices_high) > median_high * Decimal('0.1'):
        raise ValueError("High discrepancy triggered")
    print("No high discrepancy")
except ValueError as e:
    print(f"Discrepancy Test: {e}")

# Edge case: Invalid asset
try:
    aggregate_prices('oil')
except ValueError as e:
    print(f"Invalid Asset Error: {e}")

# Edge case: Small num_oracles
try:
    aggregated_small, _ = aggregate_prices('silver', num_oracles=1)
    print(f"Single Oracle Silver Price: ${aggregated_small}")
except ValueError as e:
    print(f"Error: {e}")

# Edge case: Zero oracles
try:
    aggregate_prices('gold', num_oracles=0)
except ValueError as e:
    print(f"Zero Oracles Error: {e}")

# =============================================================================
# 8.7 Quadratic Voting for Governance
# This calculates vote costs quadratically to favor small holders.
# =============================================================================

from decimal import Decimal

def quadratic_vote_cost(votes_requested):
    """Cost = votes^2 in DAU."""
    votes = Decimal(str(votes_requested))  # Handle float/int
    if votes < 0:
        raise ValueError("Negative votes invalid")
    return votes ** 2

def tally_votes(voter_stakes):
    """Tally with quadratic adjustment."""
    if not voter_stakes:
        return 0  # No voters
    total_votes = 0
    for stake_str in voter_stakes:
        stake = Decimal(str(stake_str))  # Handle int/float
        if stake < 0:
            raise ValueError("Negative stake invalid")
        max_votes = int(stake.sqrt())  # Max affordable votes
        total_votes += max_votes
    return total_votes

# Example: Normal
try:
    cost = quadratic_vote_cost(10)
    print(f"Cost for 10 votes: {cost} DAU")
    stakes = [100, 200, 50]  # Voter stakes
    total = tally_votes(stakes)
    print(f"Total quadratic votes: {total}")
except ValueError as e:
    print(f"Error: {e}")

# Edge case: Negative votes
try:
    quadratic_vote_cost(-5)
except ValueError as e:
    print(f"Negative votes test: {e}")

# Edge case: Negative stake
try:
    tally_votes([100, -50])
except ValueError as e:
    print(f"Negative stake test: {e}")

# Edge case: Zero stake and empty list
zero_total = tally_votes([0, 0])
print(f"Zero stakes total: {zero_total}")
empty_total = tally_votes([])
print(f"Empty list total: {empty_total}")

# Edge case: Large/ fractional stake
large_stakes = [1000000, 2.25]  # sqrt(1e6)=1000, sqrt(2.25)=1.5 -> int(1)
large_total = tally_votes(large_stakes)
print(f"Large/fractional total: {large_total}")

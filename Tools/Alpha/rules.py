"""Alpha design data, consumed by the editor generator; no Python runtime dependency."""
from decimal import Decimal, ROUND_CEILING

THEMES = ('ASSAULT', 'ARMORED', 'SNIPER', 'BALANCED')
WEIGHTS = ((35, 50, 10, 5), (25, 15, 50, 10), (30, 15, 20, 35), (45, 25, 20, 10))
EARLY_COUNTS = (5, 8, 11, 18, 24, 32, 40)
BASE_HP = (100, 70, 300, 80)
KILL_REWARDS = (30, 35, 60, 45)
UPGRADES = (
    ('Damage', 'DAMAGE', 120, 10, .12),
    ('Health', 'MAX HEALTH', 120, 6, .20),
    ('Speed', 'MOVE SPEED', 90, 6, .05),
    ('FireRate', 'FIRE RATE', 90, 8, .10),
    ('Reload', 'RELOAD SPEED', 70, 6, .15),
    ('Heal', 'HEAL ON KILL', 300, 4, .005),
    ('Bounce', 'RICOCHET', 600, 3, 0),
    ('Pierce', 'SHIELD PIERCE', 450, 3, 0),
)

def health_basis_points(stage):
    if stage < 1:
        raise ValueError('stage is one-based')
    d = min(stage - 1, 9)
    return 10000 + 1000*d + 50*d*d + 1600*max(stage-10, 0)

def health(kind, stage):
    return (BASE_HP[kind]*health_basis_points(stage)+5000)//10000

def price(base, owned, upgrade=None):
    growth = Decimal('1.60') if upgrade == 'Damage' else Decimal('1.65')
    return int((Decimal(base)*growth**owned/10).to_integral_value(rounding=ROUND_CEILING))*10

def batches(stage):
    return 1 if stage < 8 else 2 if stage < 12 else 3

def roster(stage, batch):
    if stage < 1 or not 1 <= batch <= batches(stage):
        raise ValueError('invalid stage/batch')
    if stage <= 3:
        return ((5,0,0,0),(6,2,0,0),(7,2,1,1))[stage-1]
    count = EARLY_COUNTS[stage-1] if stage <= 7 else 40
    theme = (stage-4)%4
    if batch%2 == 0:
        theme = 0 if theme == 3 else 3
    weights = WEIGHTS[theme]
    result = [count*w//100 for w in weights]
    order = sorted(range(4), key=lambda k: (-(count*weights[k]%100), k))
    for k in order[:count-sum(result)]:
        result[k] += 1
    return tuple(result)

def catalogue():
    return {name: {'label': label, 'cap': cap, 'step': step,
                   'prices': [price(base, level, name) for level in range(cap)]}
            for name, label, base, cap, step in UPGRADES}

"""Bounded, deterministic STEM tools for S1. No eval, model, or network.

Only complete supported question forms are routed. Unrecognized or ambiguous
requests return None and use the normal tutor, rather than guessing inputs.
"""
import re
from fractions import Fraction

# Accept correctly grouped thousands and modest decimal inputs; no exponents.
N = r'(?:\d{1,3}(?:,\d{3}){1,3}|\d{1,9})(?:\.\d{1,6})?'


def num(value):
    return Fraction(value.replace(',', ''))


def fmt(value):
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    return rf'\frac{{{value.numerator}}}{{{value.denominator}}}'


def equation(text):
    # ax +/- b = c, with a, b, c bounded integer coefficients.
    match = re.fullmatch(r'(?:solve\s+)?([+-]?\d{0,6})x\s*([+-])\s*(\d{1,6})\s*=\s*([+-]?\d{1,6})', text)
    if not match:
        return None
    a, sign, b, c = match.groups()
    a = int(a+'1') if a in ('','+','-') else int(a)
    b, c = int(b) * (1 if sign == '+' else -1), int(c)
    if a == 0:
        conclusion = 'Every value of x satisfies the equation.' if b == c else 'There is no solution.'
        return 'linear_equation', 'MAT-02', f'With a zero coefficient, the equation reduces to ${b}={c}$. {conclusion}'
    x = Fraction(c-b,a)
    return 'linear_equation', 'MAT-02', (
        f'**Step 1 — Isolate the term containing x.**\n\n'
        f'Subtract $({b})$ from both sides: ${a}x={c-b}$.\n\n'
        f'**Step 2 — Divide both sides by ${a}$.**\n\n'
        f'$$\nx={fmt(x)}\n$$\n\n'
        f'Check: ${a}\\times({fmt(x)})+({b})={fmt(a*x+b)}$.')


def solve(question, subject):
    text = question.lower().strip().replace('−','-').rstrip('?.').strip()
    if len(text) > 300:
        return None
    if subject == 'Mathematics':
        m = re.fullmatch(rf'(?:what is |calculate |find )?({N})\s*%\s+of\s+({N})', text)
        if m:
            p, n = map(num,m.groups())
            return 'percentage', 'MAT-01', (f'Convert the percentage to a fraction out of 100.\n\n'
                f'$$\n\\frac{{{fmt(p)}}}{{100}}\\times {fmt(n)}={fmt(p*n/100)}\n$$')
        m = re.fullmatch(rf'(?:calculate |find )?profit percentage\s*[:]?\s*cost(?: price)?\s*[=:]?\s*(?:ugx\s*)?({N})\s*[,;]\s*selling(?: price)?\s*[=:]?\s*(?:ugx\s*)?({N})',text)
        if m:
            cost, selling = map(num,m.groups())
            if cost == 0:
                return 'profit_percentage','MAT-13','Profit percentage on cost is undefined when cost is zero.'
            profit = selling-cost
            name = 'Profit' if profit >= 0 else 'Loss'
            return 'profit_percentage','MAT-13', (f'**{name}:** ${fmt(selling)}-({fmt(cost)})={fmt(profit)}$ UGX (signed difference).\n\n'
                f'**{name} percentage on cost:**\n\n$$\n\\frac{{{fmt(abs(profit))}}}{{{fmt(cost)}}}\\times100={fmt(abs(profit)/cost*100)}\\%\n$$')
        return equation(text)
    if subject == 'Physics':
        m = re.fullmatch(rf'(?:calculate |find )?density\s*[:]?\s*mass\s*[=:]?\s*({N})\s*g\s*[,;]\s*volume\s*[=:]?\s*({N})\s*cm(?:\^?3|³)',text)
        if m:
            mass, volume = map(num,m.groups())
            if volume == 0:
                return 'density','PHY-01','Density cannot be calculated with zero volume. Use a positive volume.'
            return 'density','PHY-01', (f'Density is mass divided by volume.\n\n'
                f'$$\n\\rho=\\frac{{{fmt(mass)}}}{{{fmt(volume)}}}={fmt(mass/volume)}\\;\\mathrm{{g/cm^3}}\n$$\n\n'
                f'In SI units: ${fmt(mass/volume*1000)}\\;\\mathrm{{kg/m^3}}$.')
        m = re.fullmatch(rf'(?:calculate |find )?weight\s*[:]?\s*mass\s*[=:]?\s*({N})\s*kg\s*[,;]\s*g\s*[=:]?\s*({N})\s*n/kg',text)
        if m:
            mass, g = map(num,m.groups())
            return 'weight','PHY-02', (f'Weight is the gravitational force on an object. Use the given gravitational field strength.\n\n'
                f'$$\nW=mg={fmt(mass)}\\times {fmt(g)}={fmt(mass*g)}\\;\\mathrm{{N}}\n$$')
    return None

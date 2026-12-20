"""Small, explicit TeX-to-Unicode subset for editable PowerPoint text.

This is a display adapter, not a symbolic algebra or formula layout engine.
Unknown commands fail rather than leaking raw TeX onto a slide. Source quotes
must stay untouched; call this only for authored slide text and numeric checks.
"""
import re
import unicodedata
from typing import NamedTuple

GREEK={
    'alpha':'α','beta':'β','gamma':'γ','delta':'δ','epsilon':'ε','varepsilon':'ϵ',
    'zeta':'ζ','eta':'η','theta':'θ','vartheta':'ϑ','iota':'ι','kappa':'κ','lambda':'λ',
    'mu':'μ','nu':'ν','xi':'ξ','omicron':'ο','pi':'π','varpi':'ϖ','rho':'ρ','varrho':'ϱ',
    'sigma':'σ','varsigma':'ς','tau':'τ','upsilon':'υ','phi':'φ','varphi':'ϕ','chi':'χ',
    'psi':'ψ','omega':'ω','Gamma':'Γ','Delta':'Δ','Theta':'Θ','Lambda':'Λ','Xi':'Ξ',
    'Pi':'Π','Sigma':'Σ','Upsilon':'Υ','Phi':'Φ','Psi':'Ψ','Omega':'Ω',
}
SYMBOLS={
    **GREEK,'times':'×','cdot':'·','pm':'±','mp':'∓','le':'≤','leq':'≤','ge':'≥','geq':'≥',
    'ne':'≠','neq':'≠','approx':'≈','sim':'∼','simeq':'≃','equiv':'≡','propto':'∝',
    'infty':'∞','degree':'°','circ':'°','angstrom':'Å','ell':'ℓ','hbar':'ℏ',
    'partial':'∂','nabla':'∇','parallel':'∥','perp':'⊥','in':'∈','notin':'∉',
    'to':'→','rightarrow':'→','leftarrow':'←','leftrightarrow':'↔',
    'Rightarrow':'⇒','Leftarrow':'⇐','Leftrightarrow':'⇔','dots':'…','ldots':'…',
    'cdots':'⋯','prime':'′','dagger':'†','ddagger':'‡','langle':'⟨','rangle':'⟩',
    'lvert':'|','rvert':'|','vert':'|','lVert':'‖','rVert':'‖',
    'sin':'sin','cos':'cos','tan':'tan','log':'log','ln':'ln','exp':'exp','det':'det',
}
WRAPPERS={'mathrm','textrm','text','mathbf','mathit','mathsf','mathtt','mathnormal','operatorname','mbox','boldsymbol','rm','bf','it'}
SUPER=dict(zip('0123456789+-=()','⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾'))|{
    'a':'ᵃ','b':'ᵇ','c':'ᶜ','d':'ᵈ','e':'ᵉ','f':'ᶠ','g':'ᵍ','h':'ʰ','i':'ⁱ','j':'ʲ','k':'ᵏ',
    'l':'ˡ','m':'ᵐ','n':'ⁿ','o':'ᵒ','p':'ᵖ','r':'ʳ','s':'ˢ','t':'ᵗ','u':'ᵘ','v':'ᵛ','w':'ʷ','x':'ˣ','y':'ʸ','z':'ᶻ',
    'A':'ᴬ','B':'ᴮ','D':'ᴰ','E':'ᴱ','G':'ᴳ','H':'ᴴ','I':'ᴵ','J':'ᴶ','K':'ᴷ','L':'ᴸ','M':'ᴹ',
    'N':'ᴺ','O':'ᴼ','P':'ᴾ','R':'ᴿ','T':'ᵀ','U':'ᵁ','V':'ⱽ','W':'ᵂ','α':'ᵅ','β':'ᵝ','γ':'ᵞ','δ':'ᵟ','φ':'ᵠ','χ':'ᵡ','θ':'ᶿ'}
SUB=dict(zip('0123456789+-=()','₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎'))|{
    'a':'ₐ','e':'ₑ','h':'ₕ','i':'ᵢ','j':'ⱼ','k':'ₖ','l':'ₗ','m':'ₘ','n':'ₙ','o':'ₒ',
    'p':'ₚ','r':'ᵣ','s':'ₛ','t':'ₜ','u':'ᵤ','v':'ᵥ','x':'ₓ','β':'ᵦ','γ':'ᵧ','ρ':'ᵨ','φ':'ᵩ','χ':'ᵪ'}


def _error(detail):
    raise ValueError('科学文本无法安全显示：'+detail+'。请改用可显示的 Unicode 符号或自然语言，复杂公式使用可编辑公式对象。')


class _Reader:
    def __init__(self,text): self.text=text;self.pos=0

    def read(self,closing=False):
        result=[]
        while self.pos<len(self.text):
            char=self.text[self.pos];self.pos+=1
            if char=='}':
                if closing:return ''.join(result)
                _error('多余的右花括号')
            if char=='{': result.append(self.read(True))
            elif char=='\\': result.append(self.command())
            elif char in '^_':
                argument=self.argument();mapping=SUPER if char=='^' else SUB
                if char=='^' and argument=='°':
                    result.append('°');continue
                # A narrow Unicode repertoire is deliberate: using an ordinary
                # character in place of a script silently changes notation.
                try:result.append(''.join(mapping[c] for c in argument if not c.isspace()))
                except KeyError: _error('不支持的上标或下标 '+argument)
            elif char=='~':result.append(' ')
            elif char=='$':continue
            else:result.append(char)
        if closing:_error('花括号未闭合')
        return ''.join(result)

    def argument(self):
        while self.pos<len(self.text) and self.text[self.pos].isspace():self.pos+=1
        if self.pos>=len(self.text):_error('公式命令缺少参数')
        char=self.text[self.pos];self.pos+=1
        if char=='{':return self.read(True)
        if char=='\\':return self.command()
        return char

    def command(self):
        if self.pos>=len(self.text):_error('末尾反斜杠没有命令')
        char=self.text[self.pos]
        if not char.isalpha():
            self.pos+=1
            if char in '()[]!':return ''
            if char in ',;: ':return ' '
            if char in '%#&_{}$':return char
            _error('不支持的公式转义 \\'+char)
        match=re.match(r'[A-Za-z]+',self.text[self.pos:]);name=match.group();self.pos+=len(name)
        if name in SYMBOLS:return SYMBOLS[name]
        if name in WRAPPERS:return self.argument()
        if name in {'left','right','displaystyle','textstyle','scriptstyle','scriptscriptstyle'}:return ''
        if name in {'quad','qquad','enspace','thinspace'}:return ' '
        if name in {'bar','overline','hat','tilde','dot','ddot','vec'}:
            value=self.argument();mark={'bar':'\u0305','overline':'\u0305','hat':'\u0302','tilde':'\u0303','dot':'\u0307','ddot':'\u0308','vec':'\u20d7'}[name]
            return ''.join(c+mark if not c.isspace() else c for c in value)
        if name in {'frac','dfrac','tfrac'}:
            numerator=self.argument();denominator=self.argument()
            return '('+numerator+')/('+denominator+')'
        if name=='sqrt':return '√('+self.argument()+')'
        _error('不支持的公式命令 \\'+name)


def scientific_text(value):
    """Convert the supported TeX subset to plain Unicode, or raise ValueError."""
    if not isinstance(value,str):_error('输入不是字符串')
    # Office fonts reliably paint the combining overline; the short macron on
    # a crystal index can disappear. Keep the marked index in the same place.
    value=re.sub(r'([0-9])\u0304',lambda m:m[1]+'\u0305',value)
    # These delimiters carry no visual meaning in a plain PowerPoint text run.
    result=_Reader(value).read()
    result=unicodedata.normalize('NFC',result)
    if '\\' in result:_error('仍包含未处理的反斜杠')
    return result


def _literal_text(value):
    if not isinstance(value,str):raise ValueError('数值核对输入必须为字符串')
    # Quotes are immutable external data and can contain the publisher's much
    # wider (occasionally malformed) TeX dialect. They must not pass through
    # the strict slide-display converter merely to inspect numeric literals.
    text=unicodedata.normalize('NFKC',value)
    # Keep fractions separated while removing formatting wrappers. This loop
    # also handles the common nested \mathrm{...} wrappers after stripping
    # control words below.
    text=re.sub(r'\\(?:frac|dfrac|tfrac)\s*\{([^{}]*)\}\s*\{([^{}]*)\}',r'(\1)/(\2)',text)
    text=re.sub(r'\\(?:quad|qquad|enspace|thinspace)\b',' ',text)
    text=re.sub(r'\\[A-Za-z]+','',text)
    text=re.sub(r'\\[()\[\]]','',text)
    text=re.sub(r'\\[,;:!]',' ',text)
    text=text.translate(str.maketrans('','','{}^_$'))
    text=''.join(c for c in unicodedata.normalize('NFD',text)
                 if unicodedata.category(c) not in {'Mn','Me','Cf'})
    # Common crystal notation has optional spaces between consecutive indices.
    text=re.sub(r'\[([0-9+−\-\s]+)\]',lambda m:'['+re.sub(r'\s+','',m.group(1))+']',text)
    return text


_NUMBER = re.compile(r'\d+(?:\.\d+)?')
_WORD = re.compile(r'[A-Za-z][A-Za-z0-9]*(?:\.[0-9]+[A-Za-z0-9]*)*')
_ELEMENT = re.compile(r'[A-Z][a-z]?')
_COMPOUND = re.compile(r'(?:[A-Z][a-z]?(?:[0-9]+(?:\.[0-9]+)?)?){2,}')
_SYMBOLS = frozenset(
    'H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn '
    'Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce '
    'Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn '
    'Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og'.split())
_ABBREVIATION = re.compile(r'[A-Z][A-Z0-9]{1,11}')
_DEFINITION_WORD = r'(?:\\\()?[$\\{}_A-Za-z0-9₀-₉.]+(?:\\\))?'
_DEFINITION_PAIR = re.compile(
    rf'(?<![A-Za-z0-9_])({_DEFINITION_WORD})\s*[(（]\s*({_DEFINITION_WORD})\s*[)）]')


def _is_counted_formula(word):
    if not any(c.isdigit() for c in word) or not _COMPOUND.fullmatch(word):
        return False
    elements = set(_ELEMENT.findall(word))
    # Repeated indexed variables such as P₁P₂ also occur in scientific text.
    return len(elements) >= 2 and elements <= _SYMBOLS


def material_definitions(sections):
    """Index unambiguous formula/abbreviation pairs explicitly printed in this paper."""
    definitions, ambiguous = {}, set()
    for section in sections:
        for match in _DEFINITION_PAIR.finditer(section['text']):
            first, second = (_literal_text(term) for term in match.groups())
            formula, alias = (first, second) if _is_counted_formula(first) else (second, first)
            if not (_is_counted_formula(formula) and _ABBREVIATION.fullmatch(alias)) or _is_counted_formula(alias):
                continue
            if alias in definitions and definitions[alias]['formula'] != formula:
                ambiguous.add(alias)
            definitions.setdefault(alias, {'formula': formula, 'section_id': section['id'], 'quote': match[0]})
    return {alias: item for alias, item in definitions.items() if alias not in ambiguous}


def cited_material_definitions(definitions, texts):
    """Return only definitions whose abbreviations appear in the given claim or evidence."""
    if not definitions:
        return {}
    words = {word for text in texts for word in _WORD.findall(_literal_text(text)) if word in definitions}
    return {word: definitions[word] for word in sorted(words)}


def numeric_tokens(value):
    """Numeric literals after TeX and Unicode typesetting normalization."""
    return set(_NUMBER.findall(_literal_text(value)))


class EvidenceTerms(NamedTuple):
    numbers: set
    directions: set
    formulas: set


# Piezoelectric coefficients in contracted notation. Bound the tensor indices
# so that 1e33, a freestanding 33 and digits in material names stay intact.
_PIEZO_COEFFICIENT = re.compile(r'(?<![a-zA-Z0-9])[de][1-3][1-6](?![a-zA-Z0-9])')


def piezo_coefficients(value):
    return set(_PIEZO_COEFFICIENT.findall(_literal_text(value)))


def evidence_terms(value, definitions=None):
    """Compare chemical identities, signed crystal directions and scalar numbers independently."""
    directions = set()
    text = unicodedata.normalize('NFKC', value)
    text = re.sub(r'\\(?:left|right)\s*', '', text)
    text = re.sub(r'\\[()\[\]]', '', text)

    def direction(match):
        try:
            notation = scientific_text(match[1])
        except ValueError:
            return match[0]
        notation = re.sub(r'[,\s]+', ' ', notation).strip()
        if not re.fullmatch(r'(?:[+−-]?[0-9][\u0304\u0305]? ?){3,4}', notation):
            return match[0]
        indices = []
        for sign, digit, bar in re.findall(r'([+−-]?)([0-9])([\u0304\u0305]?)', notation):
            if sign and bar:
                return match[0]
            indices.append(-int(digit) if sign in {'−', '-'} or bar else int(digit))
        directions.add(tuple(indices))
        return ' '

    text = re.sub(r'\[([^\[\]\n]{3,90})\]', direction, text)
    formulas = set()
    definitions = definitions or {}

    def material(match):
        word = match[0]
        if word in definitions:
            formulas.add(definitions[word]['formula'])
        elif _is_counted_formula(word):
            formulas.add(word)
        else:
            return word
        return ' '

    # PDF extraction flattens m⁸/(C⁴·F) to m8/C4F. In this unit context
    # C4F is a denominator, not the chemical identity of a material. Keep
    # the powers as tokens so an unsupported exponent still fails.
    literal = re.sub(r'(?<![a-zA-Z])(m\d{1,2}\s*/\s*\(?\s*C\d{1,2})(F)(?![A-Za-z0-9])',
                     r'\1·\2', _literal_text(text))
    remaining = _WORD.sub(material, literal)
    # A symbol is validated via its evidence, never as a measurement.
    remaining = _PIEZO_COEFFICIENT.sub(' ', remaining)
    return EvidenceTerms(set(_NUMBER.findall(remaining)), directions, formulas)


def evidence_quantities(value):
    terms = evidence_terms(value)
    return terms.numbers, terms.directions

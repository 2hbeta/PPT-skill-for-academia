"""Selected workbench functions from academic_calibration.py for this offline skill."""
import re, math, copy


FEATURES = ('reading_density', 'text_position', 'title_mode')

SPACING = ('column_spacing',)

ORDER = ('claim_order',)

SENTENCE_FORMS = {
    'trend_contrast': ('relationship', 'directions'),
    'condition_position': ('condition_first', 'quantity_first'),
}

SENTENCE_CUES = {
    'trend_contrast': (
        '两项指标变化相反且观察句已交代各自方向时，结论可直接点明二者变化方向相反，不推断因果。',
        '两项指标变化相反时，结论分别写明哪个量上升、哪个量下降，避免只说变化相反。'),
    'condition_position': (
        '需要限定结论的实验条件放在这句话开头，再说测量结果。',
        '需要限定实验条件时，先说所测物理量，紧接着在同一句中交代条件和结果。'),
}

WORDING = ('caption_condition', 'takeaway_values', 'caption_relation', *SENTENCE_FORMS)

CAPTION_FIELDS = ('caption_condition', 'caption_relation')

TREND_ROLES = ('composition_share', 'distinct_observables')

ROLE_FIELDS = {
    'experimental_condition': 'takeaway_values',
    'individual_reading': 'takeaway_values',
    'standard_plot_name': 'caption_relation',
    'sweep_response': 'caption_relation',
    'variable_dependence': 'caption_relation',
    **dict.fromkeys(TREND_ROLES, 'trend_contrast'),
}

ROLE_CUES = {
    'composition_share': (
        '比较同一总体中两种组分的占比时，若同一条件变化下确实一升一降，可在结论归纳为“占比变化方向相反”。'
        '观察句列清各自的增减与读数。不可推断只有两种组分、等量转化或因果关系。',
        '比较同一总体中两种组分的占比时，分别交代哪一项升高、哪一项降低。'),
    'distinct_observables': (
        '不同物理量在同一区间一升一降时，可归纳为变化方向相反。限于该区间，不据此推断耦合或因果。',
        '对不同物理量，若证据只显示它们随同一变量变化，分别写清哪个上升、哪个下降。'
        '共用横轴不能证明二者挂钩，不用“相反”替代各自趋势。'),
    'experimental_condition': ('用简短的温度、外场等条件或阈值限定结论的适用范围。',
                               '把实验条件写在紧邻结论的观察句中，确保结论的范围仍然明确。'),
    'individual_reading': ('概括整组趋势时可附上有代表性的实测值。',
                           '个别样品的读数放在观察句，结论概括整组变化。'),
    'standard_plot_name': ('有标准图名时也可点明自变量和测量量。',
                           '若谱名已完整表达测量关系，直接写样品与标准图名，例如 X 射线衍射谱、X 射线光电子能谱。'),
    'sweep_response': ('磁滞、热滞等回线尽量写清测量量和扫描变量，例如“双层膜的磁化强度与外磁场的关系”。变量以图轴为准。',
                       '同行熟悉的回线名已指明横纵轴时，图题保留能区分样品或测量条件的限定词。'),
    'variable_dependence': ('若只写物理量会丢失自变量，图题写清什么量随什么条件变化。'
                            '多条曲线共用横轴时，分别指明它们和横轴变量的关系。',
                            '图例和坐标已完整说明依赖关系时，图题可简写样品与测量量。'),
}

TOPIC = re.compile(r'对.{1,24}的影响$|与.{1,24}的关系$|.{1,20}随.{1,16}的变化$')

TITLE = '标题说明变量与研究对象，例如“薄膜厚度与表面粗糙度的关系”或“沉积温度对薄膜极化的影响”。把变化方向和结论放在正文。'

DETAIL = ('图旁有空间且原文支持时，保留能区分不同样品或区间的具体观察和一条概括整组结果的结论。'
          '不为填空重复凑字。每点都要有对应证据，遵守 max_points。')

POSITION = '单幅接近方形的曲线图，优先左图右文。宽幅对照图给子图和文字留足间距。'

def wording_choices(layer):
    """Return signed choices, keeping reviewed corrections distinct from votes."""
    choices = {}
    for name in WORDING:
        if any(ROLE_FIELDS.get(role)==name for role in layer.get('by_role',{}).get('weights',{})):
            continue  # Never apply both the pooled and the conditional vote.
        count = layer.get('samples', {}).get(name, 0)
        weight = layer.get('weights', {}).get(name, 0)
        if count >= 2 and abs(weight) >= .5:
            choices[name] = 1 if weight > 0 else -1
        elif name == 'caption_relation' and count < 2 and name in layer.get('corrections', ()):
            choices[name] = 1
    return choices

def role_choices(layer):
    """One comparison suggests a provisional preference. Balanced votes abstain."""
    by_role = layer.get('by_role', {})
    choices = {}
    for role, weight in by_role.get('weights',{}).items():
        count = by_role.get('samples',{}).get(role,0)
        minimum, threshold = (2, .5) if role in TREND_ROLES else (1, .25)
        if role in ROLE_FIELDS and count >= minimum and abs(weight) >= threshold:
            choices[role] = 1 if weight>0 else -1
    return choices

def caption_role(role, a, b):
    """Refine a broad plot-name comparison using both captions, never the vote.

    Old keys keep their original role and prediction for historical scoring.
    A sweep and a named spectrum can carry different preferences.
    """
    if role=='standard_plot_name' and any(re.search(
            r'(?:磁滞|电滞|热滞|滞回|磁化|极化|伏安)(?:特性)?(?:回线|曲线)|hysteresis loop',
            slide['points'][0],re.I) for slide in (a,b)):
        return 'sweep_response'
    return role

def predict_wording(layer, subject, role, a, b):
    """Predict before review using a side-independent, preassigned role."""
    if subject in SENTENCE_FORMS and role is None:
        direction = wording_choices(layer).get(subject)
    elif ROLE_FIELDS.get(role) == subject:
        direction = role_choices(layer).get(caption_role(role,a,b))
    else:
        raise ValueError('题目用途与措辞对照项不一致')
    if direction is None:
        return None
    return 'A' if _wording_difference(a,b,subject)*direction > 0 else 'B'

def order_preference(layer, instructions='', *, caption=True, max_points=4):
    """Share one abstention threshold between the writer and blind predictions."""
    weight=layer.get('weights',{}).get('claim_order',0)
    if (not caption or max_points<4 or layer.get('samples',{}).get('claim_order',0)<2 or abs(weight)<.5
            or re.search(r'保留原文|不改(?:文字|措辞|文案)|逐字|照抄|原话|顺序|总分|分总|'
                         r'先.{0,8}(?:说|写|讲|看|放|列|数据|现象|证据|结论|观点|结果)|'
                         r'(?:数据|结论|证据|观察).{0,6}(?:前|后|顶|底|头|尾)|结论式|倒金字塔|'
                         r'(?:claim|conclusion|data|evidence)[ -]first',instructions,re.I)):
        return 0
    return 1 if weight>0 else -1

def predict_order(layer,a,b):
    difference=order_difference(a,b)
    direction=order_preference(layer)
    return ('A' if difference*direction>0 else 'B') if direction else None

def context_cues(layer, instructions):
    """Edited reasons refine the use of a value without adding a preference vote."""
    if re.search(r'保留原文|不改(?:文字|措辞|文案)|逐字|照抄|原话|结论|小结|数值|数字|定量|定性|精简|少字|'
                 r'峰值|测量条件|实验条件|takeaway', instructions, re.I):
        return set()
    return {'condition_in_context','selective_peak'}.intersection(layer.get('corrections', ()))

def sentence_guidance(layer, instructions=''):
    """A reviewed reason may suggest a phrasing without becoming a prediction."""
    if re.search(r'措辞|句式|句首|开头|先写|先讲|先说|原句|保留.*(?:文字|原文)|只改(?:排版|版式)|'
                 r'不改(?:文字|文案|结论)|逐字|照抄|原话|结论.{0,6}(?:写成|改成|用|只写)|'
                 r'verbatim|wording',instructions,re.I):
        return []
    parts = [SENTENCE_CUES[k][int(v<0)] for k,v in wording_choices(layer).items() if k in SENTENCE_FORMS]
    choices = role_choices(layer)
    by_role = layer.get('by_role',{})
    for role in TREND_ROLES:
        sign = choices.get(role)
        if sign:
            parts.append(ROLE_CUES[role][int(sign<0)])
        elif (role in layer.get('corrections',{}) and by_role.get('samples',{}).get(role)==1
              and (weight := by_role.get('weights',{}).get(role))):
            # The note is version-bound. A second, conflicting choice cancels the suggestion.
            parts.append('可考虑以下写法。'+ROLE_CUES[role][int(weight<0)])
    return parts

def wording_guidance(layer, instructions='', *, caption=True, max_points=4):
    """Use only reviewed, fixed instructions. Do not send ballot text to the model."""
    if re.search(r'保留原文|不改(?:文字|措辞|文案)|逐字|照抄|原话', instructions):
        return ''
    parts = sentence_guidance(layer,instructions)
    cues = context_cues(layer, instructions)
    for role,direction in sorted(role_choices(layer).items()):
        if role in TREND_ROLES:
            continue
        if ((role=='experimental_condition' and 'condition_in_context' in cues)
                or (role=='individual_reading' and 'selective_peak' in cues)):
            continue
        if ROLE_FIELDS[role] in CAPTION_FIELDS:
            if not caption or re.search(r'图题|图名|图注|caption', instructions, re.I):
                continue
        elif re.search(r'结论|小结|数值|数字|定量|定性|精简|少字|takeaway', instructions, re.I):
            continue
        count=layer['by_role']['samples'][role]
        parts.append(('可考虑以下写法。' if count==1 else '')+ROLE_CUES[role][int(direction<0)])
    for name,score in wording_choices(layer).items():
        if name in SENTENCE_FORMS:
            continue
        if name in CAPTION_FIELDS:
            if not caption or re.search(r'图题|图名|图注|caption', instructions, re.I):
                continue
            if name == 'caption_relation':
                parts.append('曲线图的图题交代测量量与自变量的关系，说明什么量随什么条件变化。'
                             '多个纵轴量共用横轴时分别对应同一自变量，不推断两者互为因果。'
                             '显微照片和结构示意图沿用基本图名。' if score > 0 else
                             '图题优先使用简洁的通用测量名称，图轴已清楚时可省去变量关系。')
            else:
                parts.append('图题简要写清比较条件、样品和测量量。' if score > 0 else
                             '图题简写样品和测量量。对照条件放在图例或图旁正文。')
        elif not re.search(r'结论|小结|数值|数字|定量|定性|精简|少字|takeaway', instructions, re.I):
            parts.append('结论中优先写出能说明变化幅度或适用条件的原文数值及单位。' if score > 0 else
                         '结论概括趋势。关键数值、条件和单位保留在图旁可见的观察句里。')
    if 'condition_in_context' in cues:
        parts.append('首次讲到某项测量或条件改变时，把理解结论所需的实验条件和单位写在本页图题、结论或紧邻的观察句中。'
                     '核对同一对象和测量的前文及本页文字，已经交代且未变化的条件可不在结论里重复。'
                     'previous_mentions 只用于判断前文是否交代，不是本页证据。数值相同不代表测量条件相同。')
    if 'selective_peak' in cues:
        parts.append('讨论趋势时，结论概括变化方向。只有峰值大小本身决定结论或比较结果时才特别强调峰值。'
                     '要求展示的读数和单位保留在本页，观察句已给出的数值无需在结论里再写一次。')
    if 'summarize_comparison' in layer.get('corrections', ()) and not re.search(
            r'结论|小结|只.{0,5}(?:描述|数据|读数)|takeaway', instructions, re.I):
        parts.append('结论归纳整组对照支持的规律，指出变量改变时结果怎样变化，不得超出测量范围。')
    if (caption and 'caption_summary' in layer.get('corrections', ())
            and not re.search(r'图题|图名|图注|caption', instructions,re.I)):
        parts.append('图题可用准确概括曲线特征的术语，保留被测量，例如“薄膜的电阻率热滞回线”。'
                     '若会遗漏重要变量就写明变量关系。只有原文和本页曲线均支持时才能写热滞等特征。')
    if (caption and 'term_encodes_axes' in layer.get('corrections', ())
            and not re.search(r'图题|图名|图注|caption', instructions,re.I)):
        parts.append('面向同行时，先判断术语能否同时指明两轴。例如“准静态与动态极化回线”已说明测量关系，'
                     '不必重复解释两轴。“晶格参数”只给出了量名，还要写明它随哪个变量变化。'
                     '区分沉积温度、退火温度和测量温度。仅在确有滞回时使用“电滞回线”。')
    if parts:
        parts.append('以本次要求和原文为准。证据不足时只写可以核实的内容。')
    order=order_preference(layer,instructions,caption=caption,max_points=max_points)
    if order:
        from revision_layout import active_settings
        arrows = active_settings({'rendering':{'arrow_bullets':True}},instructions).get('arrow_bullets')
        parts.append('有两条独立观测且单页装得下时，'+
                     ('图题之后先用一句话给出结论，再用两条观测数据支持它。' if order>0 else
                      '图题之后先列两条观测数据，最后用一句话给出结论。')+
                     ('仅结论用箭头标注。' if arrows else '')+
                     '讲者备注按正文的顺序展开，逐条说清对应的样品、条件和读数。')
    return ''.join(parts)

def wording_index(slide, name):
    """A takeaway is the marked claim, irrespective of presentation order."""
    if name in CAPTION_FIELDS:
        return 0
    arrows = slide.get('arrow_points')
    if (not isinstance(arrows, list) or len(arrows) != 1 or type(arrows[0]) is not int
            or not 0 < arrows[0] < len(slide['points'])):
        raise ValueError('结论措辞盲评需要唯一的箭头结论')
    return arrows[0]

def _sentence_difference(a, b, name, target):
    """Read both forms from the sealed plan. Never infer a label from a vote."""
    forms = a['paper_talk'].get('sentence_forms', {})
    positive, negative = SENTENCE_FORMS[name]
    x, y = (s['points'][target] for s in (a,b))
    if (not isinstance(forms,dict) or set(forms)!={positive,negative}
            or (x,y) not in ((forms[positive],forms[negative]),(forms[negative],forms[positive]))):
        raise ValueError('结论句与预先登记的两种写法不符')
    # No change in numeric readings, references, or other source metadata.
    def numbers(text):
        return sorted(re.findall(r'[+−-]?\d+(?:\.\d+)?',text))
    def evidence(slide):
        data = copy.deepcopy(slide.get('paper_evidence',{}))
        matched = False
        for claim in data.get('claims',[]):
            if claim.get('text')==slide['points'][target] and claim.get('quote'):
                claim['text']=None
                matched = True
        if not matched:
            raise ValueError('结论缺少原文证据')
        return data
    if numbers(x)!=numbers(y) or evidence(a)!=evidence(b):
        raise ValueError('句式对照不得更换数字、图号或原文证据')
    return 1 if x==forms[positive] else -1

def _wording_difference(a, b, name):
    """Only a single evidence-backed caption OR arrow sentence may change."""
    if (not a.get('paper_talk', {}).get('caption_first') or len(a['points']) < 2
            or len(a['points']) != len(b['points'])
            or any(a.get(k) != b.get(k) for k in set(a) | set(b)
                   if k not in ('points', 'paper_evidence'))):
        raise ValueError('语言盲评必须固定版式、原图、标题和备注')
    changes = [i for i, (x, y) in enumerate(zip(a['points'], b['points'])) if x != y]
    caption = name in CAPTION_FIELDS
    target = wording_index(a, name)
    if changes != [target] or (target in a.get('arrow_points', [])) == caption:
        raise ValueError('语言盲评每组只能改指定的一条图题或结论')
    if name in SENTENCE_FORMS:
        return _sentence_difference(a,b,name,target)
    values = []
    for slide in (a, b):
        text = slide['points'][target]
        if not any(c.get('quote') and c.get('text') == text
                   for c in slide.get('paper_evidence', {}).get('claims', [])):
            raise ValueError('备选文字没有对应的原文证据')
        # A basic title remains on both pages. A numeral in a chemical formula
        # alone cannot turn a qualitative conclusion into a measured value.
        pattern = {
            'caption_condition': r'^不同.{1,16}',
            'caption_relation': r'随.{1,20}(?:变化|演变|依赖)|(?:与|和).{1,16}的关系$',
            'takeaway_values': r'(?<![A-Za-z])\d+(?:\.\d+)?\s*(?:[μµu]C/cm(?:²|2)|kV/cm|nm|μm|µm|mm|eV|meV|Hz|K|°\s*C|℃|V|mA|mT|T|%|Ω)(?![a-zA-Z])',
        }[name]
        values.append(int(bool(re.search(pattern, text))))
    if values[0] == values[1]:
        raise ValueError('两版文字未形成可识别的单项对照')
    return values[0] - values[1]

def conclusion_first(slide):
    """Controlled trial only. Rotate three intact rows, keeping evidence by text."""
    if (len(slide.get('points',[]))!=4 or len(set(slide['points']))!=4
            or not slide.get('paper_talk',{}).get('caption_first')
            or slide['paper_talk'].get('comparison_group') or slide.get('arrow_points')!=[3]
            or slide.get('paper_highlights')!=[3] or len(slide.get('visuals',[]))!=1
            or not set(slide['points']).issubset({c['text'] for c in slide.get('paper_evidence',{}).get('claims',[])
                                                  if c.get('quote')})):
        raise ValueError('顺序对照需有图题、两条观察和一条带箭头的结论，且均有证据')
    source=slide['layout']['points']
    if len(source)!=4 or len({tuple(row['frame'][k] for k in ('x','w','h')) for row in source[1:]})!=1:
        raise ValueError('对照页的三行需共用相同列宽和行高')
    result=copy.deepcopy(slide)
    for dest,src in enumerate((3,1,2),1):
        result['points'][dest]=slide['points'][src]
        result['layout']['points'][dest]=dict(source[src],frame=source[dest]['frame'].copy())
    result.update(arrow_points=[1],paper_highlights=[1])
    return result

def order_difference(a,b):
    if b.get('arrow_points')==[3] and conclusion_first(b)==a:
        return 1
    if a.get('arrow_points')==[3] and conclusion_first(a)==b:
        return -1
    raise ValueError('讲述顺序对照只能改变结论位置，不能改变内容、证据、样式或备注')

def enabled(profile):
    layer = profile.get('single_page')
    if not isinstance(layer, dict) or not isinstance(layer.get('weights'), dict):
        return {}
    weights = layer['weights']
    if not all(type(weights.get(k)) in (int,float) and abs(weights[k]) <= 4 for k in FEATURES):
        return {}
    for k in WORDING + SPACING + ORDER:
        if k in weights and (type(weights[k]) not in (int, float) or not abs(weights[k]) <= 4
                             or not isinstance(layer.get('samples'), dict)
                             or type(layer['samples'].get(k)) is not int or layer['samples'][k] < 0):
            return {}
    if layer.get('body_ink') and not all(re.fullmatch('[0-9A-Fa-f]{6}', str(layer.get(k,'')))
                                         for k in ('body_ink','highlight')):
        return {}
    return layer

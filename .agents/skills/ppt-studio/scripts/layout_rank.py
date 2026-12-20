"""Selected workbench functions from academic_policy.py for this offline skill."""
import re


VERSION = '学术排版 PPO 1'

CORE = ('smallest_plot_width', 'smallest_plot_height', 'plot_top_difference',
        'plot_height_difference', 'layout_defects', 'extra_pages', 'edited',
        'parallel_new_page', 'sequence_new_page')

PRIORS = {'usable_area': 1.45, 'caption_fit': .8, 'title_fit': .31, 'body_fit': .45,
          'conclusion_marks': .27, 'detail_fit': .55, 'primary_intent': .28,
          'panel_edit': -.10}

FEATURES = (*CORE, *PRIORS)

CAPS = (.34, .445)

def pagination_guidance(profile):
    rules = profile.get('pagination', {})
    result = ''
    if rules.get('different_variables') == 'progressive':
        result += '先解释一个变量，再讲该变量对另一物理量的影响时，优先分步翻页。'
    if rules.get('dense_comparison') == 'progressive':
        result += '两图信息密集、各需细读时优先分页。若合看会看不清坐标，每页只放大一张图。'
    if rules.get('shared_time_axis') == 'together':
        result += '时间范围和刻度一致、只需对照趋势的两条时间曲线优先同页。'
    return result

def features(boxes, *, edited=True, extra=False, sequence=False, defects=0., captions=0.,
             title=0., body=0., arrows=0., detail=0., primary=True, parts=False, compare=True):
    """Measure the actual visible rectangles, not the reserved image placeholders."""
    smallest = min(b['w'] for b in boxes), min(b['h'] for b in boxes)
    def spread(key):
        values = [b[key] for b in boxes]
        return max(values) - min(values) if compare else 0.
    area = sum(b['w'] * b['h'] for b in boxes) / (2 if extra and not compare else 1)
    return [float(x) for x in (
        min(smallest[0], CAPS[0]), min(smallest[1], CAPS[1]), spread('y'), spread('h'),
        defects, extra, edited, extra and not sequence, extra and sequence,
        min(area, .48), captions, title, body, arrows, detail, primary, parts)]

def score(vector, weights):
    return sum(x*w for x, w in zip(vector, weights, strict=True))

def rank(options, model):
    """Choose with the actor. Veto regressions against the first safe baseline."""
    first = score(options[0]['features'], model['reward'])
    for row in options:
        row['reward'] = score(row['features'], model['reward'])
        row['policy'] = score(row['features'], model['actor'])
    return max((o for o in options if o['reward'] >= first - 1e-8), key=lambda o: o['policy'])

def decision(options, selected):
    return dict(version=VERSION, selection=selected['name'], candidates=[
        dict(name=o['name'], reward=round(o['reward'], 4), policy=round(o['policy'], 4),
             **({'personal_delta':round(o['preference']-options[0]['preference'],4)} if 'preference' in o else {}))
        for o in options])

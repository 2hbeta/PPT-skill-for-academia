"""Selected workbench functions from revision_layout.py for this offline skill."""
import re


def active_settings(prefs, request):
    settings = dict(prefs.get('rendering', {}))
    if re.search(r'保留原(?:来|有|稿)?(?:排版|版式|布局)|(?:不要|不|禁止)(?:改|动|调整)(?:排版|布局|版式)', request):
        return {}
    if re.search(r'(?:不要|不用|取消|去掉|禁用|不加|不使用).{0,5}(?:箭头|项目符号)|圆点|no (?:arrows?|bullets?)', request, re.I):
        settings.pop('arrow_bullets', None)
    if re.search(r'(?:不要|不用|取消|去掉|不加|无需).{0,4}标题|no title', request, re.I):
        settings['detail_title'] = False
    return settings

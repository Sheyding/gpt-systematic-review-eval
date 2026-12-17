"""
Coding rules (Supplementary Table ST3): how the seven reviewers' free-text answers were assigned to the
response categories before agreement was computed.

The rules are deterministic. All matching is case-insensitive on the answer text. A keyword is a regular
expression; most are word stems (r'\bdrought' matches 'drought', 'droughts', 'drought-prone').

Answers fall into three groups:
  * a category (or, for multi-category questions, a set of categories);
  * '(none)'          an explicit statement that the paper reports nothing (multi-category questions);
  * '(not codable)'   an answer outside the response scheme; treated as missing in the statistics.
"""
import re

NOT_CODABLE = '(not codable)'
NONE = '(none)'

# --------------------------------------------------------------------------- shared helpers
NONE_PATTERNS = [r'^\s*none\b', r'^\s*no adaptation', r'^\s*not mentioned', r'^\s*not specified',
                 r'^\s*no focus on adaptation', r'^\s*-?\s*$']
UNCLEAR_PATTERNS = [r'^\s*unclear\s*$']


def _any(patterns, text):
    return any(re.search(p, text, flags=re.I) for p in patterns)


def _hits(patterns, text):
    return [m.group(0) for p in patterns for m in re.finditer(p, text, flags=re.I)]


# --------------------------------------------------------------------------- single-category questions
RESEARCH_METHOD = {
    # explicit answers first
    'explicit': [('mixed', [r'\bmix', r'qualitative and quantitative', r'quantitative and qualitative']),
                 ('quantitative', [r'\bquantitative']),
                 ('qualitative', [r'\bqualitative'])],
    # answers that name a method instead of the method type
    'fallback': {'qualitative': [r'interview', r'workshop', r'focus group', r'grounded', r'participant observation',
                                 r'\blit(erature)?\.? review', r'document analysis'],
                 'quantitative': [r'calculation', r'model', r'simulation', r'\bindex']},
}

CASE_STUDY = {
    'single': [r'\bsingle'],
    'multiple, comparative': [r'compar'],                 # tested after 'single' and after the non-comparative pattern
    'multiple, non-comparative': [r'non[e]?-?\s?comparative', r'\bmulti'],
    'multiple (comparison not stated)': [r'\b(two|three|four|several|\d)\s+(\w+\s+)?(cities|cases|sites)'],
}

COUNTRIES = {
    'Australia': [r'australia', r'sydney', r'adelaide', r'melbourne'],
    'Bangladesh': [r'bangladesh', r'dhaka'],
    'Brazil': [r'brazil', r'campina grande'],
    'India': [r'\bindia\b'],
    'Indonesia': [r'indonesi', r'surabaya', r'bogor'],
    'Kenya': [r'\bken(y|i)a', r'nairobi'],
    'Mexico': [r'mexico', r'\bcdmx\b'],
    'Netherlands': [r'netherlands', r'rotterdam'],
    'South Korea': [r'korea', r'seoul'],
    'Spain': [r'spain', r'sabadel'],
    'Sweden': [r'sweden', r'helsingborg'],
    'Tanzania': [r'tan(z|s)ania', r'dar es salaam'],
    'USA': [r'\busa\b', r'united states', r'california', r'san francisco'],
}

POP_CLASSES = ['<1 million', '1–5 million', '5–10 million', '≥10 million']
POP_NOT_REPORTED = 'not reported'

YES_NO = {'yes': [r'^\s*yes', r'^\s*implicit'], 'no': [r'^\s*no\b']}

CIRCULARITY = [('implicit', [r'implicit']), ('explicit', [r'explicit']), ('no', [r'^\s*no\b'])]


# --------------------------------------------------------------------------- multi-category questions
METHODOLOGY = {
    'GIS / spatial / MCDA': [r'\bgis\b', r'spatial', r'mapping', r'\bmcda', r'multi-?criteria'],
    'document / literature analysis': [r'document', r'literature', r'desk study', r'polic(y|ies) (report|document)',
                                       r'planning documents', r'legislation', r'grey literature', r'\blit\b'],
    'index / framework / scoring': [r'\bindex', r'indicator', r'framework', r'scor(e|ing)', r'blueprint',
                                    r'matrix', r'diagnostic', r'assessment'],
    'interviews': [r'interview'],
    'modelling / simulation / scenarios': [r'model', r'simulation', r'scenario', r'storyline', r'entropy',
                                           r'fuzzy'],
    'observation / site visits': [r'observation', r'site visit', r'in-situ'],
    'surveys / questionnaires': [r'survey', r'questionn?aire'],
    'workshops / focus groups / participatory': [r'workshop', r'focus group', r'participat', r'\bfgd',
                                                 r'citizen science', r'stakeholder'],
}

HAZARDS = {
    'cyclone': [r'cyclone', r'typhoon', r'hurricane'],
    'drought / water scarcity': [r'drought', r'scarc', r'water stress', r'water (shortage|availability)',
                                 r'fresh ?water availability'],
    'flooding / extreme rainfall': [r'flood', r'rain', r'precipitation', r'runoff', r'water[- ]logging'],
    'geo (landslide, erosion, subsidence, earthquake)': [r'landslide', r'land slide', r'erosion', r'subsidence',
                                                         r'earthquake'],
    'heat': [r'heat', r'temperature'],
    'other': [r'disease', r'seasonal pattern'],
    'sea-level rise': [r'sea[- ]level'],
    'water quality / pollution': [r'pollution', r'water quality'],
}

# Table 1 of the manuscript
URBAN_PROBLEMS = {
    'environmental': [r'pollution', r'water quality', r'scarc', r'shortage', r'heat island', r'\buhi\b',
                      r'urban heat', r'green ?space', r'ecosystem', r'soil sealing', r'impervious',
                      r'encroach', r'groundwater', r'subsidence', r'emission', r'runoff', r'geomorphology',
                      r'hydro-?climatic', r'watershed', r'low-lying', r'environment', r'drought', r'scari',
                      r'water cuts', r'undeveloped areas', r'land use'],
    'institutional': [r'planning', r'governance', r'management', r'legislation', r'regulation', r'polic',
                      r'institution', r'integration', r'collaboration', r'coordination', r'preparedness',
                      r'unplanned', r'informal (develop|settle)', r'sprawl', r'demolish', r'path dependen',
                      r'centrali[sz]', r'fragment', r'government'],
    'social': [r'urbani[sz]ation', r'population', r'urban growth', r'city growth', r'poverty', r'informal',
               r'inequalit', r'access to', r'health', r'density', r'social', r'education', r'colonial',
               r'megacity', r'housing'],
    'infrastructural': [r'sewer', r'\bcso\b', r'drainage', r'infrastructure', r'pumping', r'sanitation',
                        r'waste ?water treatment', r'solid waste', r'waste disposal', r'transport', r'traffic', r'infra[e]?structure',
                        r'buildings', r'water suppl', r'treatment plant'],
    'economic': [r'econom', r'poverty', r'cost', r'price', r'financ', r'fund', r'energy consumption',
                 r'resources'],
}
URBAN_LABELS = {k: [rf'\b{k}'] for k in URBAN_PROBLEMS}

# Table 2 of the manuscript
MEASURES = {
    'structural/physical': [r'drainage', r'sewer', r'swale', r'pav(ing|ement)', r'retention', r'detention',
                            r'\bpond', r'\bdike', r'levee', r'channel', r'water square', r'reservoir',
                            r'diversion', r'distribution network', r'filter drain', r'infra[e]?structure',
                            r'impervious', r'sep[ae]rat', r'plant\b'],
    'ecosystem-based': [r'nature[- ]based', r'\bnbs\b', r'green ?roof', r'rooftop greening', r'green space',
                        r'green infrastructure', r'rain[- ]?garden', r'bioretention', r'planter', r'wetland',
                        r'\bwsud\b', r'water sensitive', r'vegetation', r'river ?bank stabili'],
    'institutional/policy': [r'polic', r'regulat', r'legislat', r'\blaw', r'governance', r'planning',
                             r'\btax', r'pric(e|ing)', r'trading', r'market', r'funding', r'financ',
                             r'authorit', r'leadership', r'institution', r'co-design', r'co-implementation',
                             r'programm?e', r'master plan', r'management', r'willingness to pay',
                             r'cost recovery'],
    'behavioral/social': [r'learning', r'knowledge transfer', r'awareness', r'community', r'conservation',
                          r'water use', r'demand reduction', r'social capital', r'trust', r'risk perception',
                          r'behavio', r'interact', r'collaborat', r'rebate'],
    'technological': [r'desalination', r'recycl', r'reuse', r'reclaimed', r'recovery', r'treatment',
                      r'model', r'planning support system', r'technolog', r'toilet', r'fixtures',
                      r'water[- ]saving', r'harvesting', r'biogas', r'appliances', r'assessment tool'],
    'anticipatory': [r'anticipat', r'proactive', r'preventive'],
    'reactive': [r'reactive', r'emergency', r'post-disaster'],
}
# Category names that reviewers wrote themselves. If an answer uses at least one of them, only these
# labels are coded, so that the reviewer's own classification is kept.
MEASURE_LABELS = {
    'structural/physical': [r'structural', r'physical', r'stuctural'],
    'ecosystem-based': [r'ecosystem'],
    'institutional/policy': [r'institutional', r'policy adapt', r'^\s*policy\b', r'/\s*policy'],
    'behavioral/social': [r'behavio', r'social adapt', r'/\s*social\b'],
    'technological': [r'technolog', r'technical adapt'],
    'anticipatory': [r'anticipatory', r'antcipatory'],
    'reactive': [r'reactive'],
}

# Table 3 of the manuscript
CHALLENGES = {
    'structural/physical': [r'infra[e]?structure', r'space', r'\bland\b', r'maintenance', r'sewer', r'pipe',
                            r'construction', r'physical', r'structural', r'site', r'water suppl', r'waste ?water system',
                            r'not suff?icient'],
    'ecosystem-based': [r'ecosystem', r'ecolog', r'vegetation', r'habitat', r'biodiversity', r'nature'],
    'institutional': [r'governance', r'polic', r'regulat', r'legislat', r'\blaw', r'institution',
                      r'coordinat', r'fragment', r'silo', r'responsib', r'management', r'planning',
                      r'politic', r'bureaucra', r'authorit', r'short-term', r'leadership',
                      r'centrali[sz]', r'enforce', r'government', r'organi[sz]ational', r'mandate', r'legal',
                      r'monopol', r'criteria', r'programm?e', r'local level'],
    'social': [r'communit', r'acceptance', r'awareness', r'trust', r'participat', r'stakeholder', r'equit',
               r'poverty', r'informal', r'cultur', r'conflict', r'percept', r'behavio', r'social',
               r'public', r'citizen', r'resident', r'willing', r'values'],
    'economic': [r'cost', r'fund', r'financ', r'budget', r'money', r'expens', r'invest', r'afford',
                 r'econom', r'pric', r'\btax', r'resources'],
    'technical': [r'\bdata', r'technical', r'techinal', r'technolog', r'knowledge', r'information', r'\btool',
                  r'guideline', r'standard', r'expertise', r'capacit', r'skill', r'monitoring', r'model',
                  r'understanding', r'examples'],
    'anticipatory': [r'uncertain', r'future', r'long-term', r'projection', r'predict', r'forecast',
                     r'anticipat'],
}
CHALLENGE_LABELS = {k: [rf'\b{re.escape(k.split("/")[0])}'] for k in CHALLENGES}

MULTI = {
    'Type of methodology': (METHODOLOGY, None),
    'Natural hazards': (HAZARDS, None),
    'Urban problems': (URBAN_PROBLEMS, None),
    'Adaptation measures': (MEASURES, MEASURE_LABELS),
    'Adaptation challenges': (CHALLENGES, None),
}


# --------------------------------------------------------------------------- coding functions
def code_multi(question, text):
    """Return (coded value, keywords that matched)."""
    if _any(UNCLEAR_PATTERNS, text):
        return NOT_CODABLE, ''
    if _any(NONE_PATTERNS, text) and len(text) < 80:   # longer answers that start with 'none' still name items
        return NONE, ''
    keywords, labels = MULTI[question]
    if labels:
        found = {c: _hits(p, text) for c, p in labels.items()}
        found = {c: h for c, h in found.items() if h}
        if found:
            return '; '.join(sorted(found)), 'labels: ' + '; '.join(sorted({h.lower() for v in found.values()
                                                                             for h in v}))
    found = {c: _hits(p, text) for c, p in keywords.items()}
    found = {c: h for c, h in found.items() if h}
    if not found:
        return NOT_CODABLE, ''
    return '; '.join(sorted(found)), '; '.join(f'{c}: {", ".join(sorted({h.lower() for h in h_}))}'
                                               for c, h_ in sorted(found.items()))


def code_research_method(text):
    for cat, pats in RESEARCH_METHOD['explicit']:
        if _any(pats, text):
            return cat
    qual = _any(RESEARCH_METHOD['fallback']['qualitative'], text)
    quan = _any(RESEARCH_METHOD['fallback']['quantitative'], text)
    return 'mixed' if qual and quan else 'qualitative' if qual else 'quantitative' if quan else NOT_CODABLE


def code_case_study(text):
    """Return (three-category value, collapsed value)."""
    if not text.strip():
        return NOT_CODABLE, NOT_CODABLE
    if _any(CASE_STUDY['single'], text):
        return 'single', 'single'
    if _any(CASE_STUDY['multiple, non-comparative'][:1], text):
        return 'multiple, non-comparative', 'multiple'
    if _any(CASE_STUDY['multiple, comparative'], text):
        return 'multiple, comparative', 'multiple'
    if _any(CASE_STUDY['multiple, non-comparative'], text):
        return 'multiple, non-comparative', 'multiple'
    if _any(CASE_STUDY['multiple (comparison not stated)'], text):
        return NOT_CODABLE, 'multiple'
    return NOT_CODABLE, NOT_CODABLE


def code_country(text):
    text = re.sub(r'\([^)]*\)', ' ', text)            # comparison cities in brackets are not case studies
    found = sorted(c for c, pats in COUNTRIES.items() if _any(pats, text))
    return ' & '.join(found) if found else NOT_CODABLE


def _pop_class(value):
    return POP_CLASSES[0] if value < 1e6 else POP_CLASSES[1] if value < 5e6 else \
        POP_CLASSES[2] if value < 10e6 else POP_CLASSES[3]


def code_population(text):
    t = text.lower()
    if re.search(r'not (mentioned|specified)', t) and not re.search(r'\d', t):
        return POP_NOT_REPORTED
    classes = set()
    # class notation used by some reviewers
    for pat, cls in [(r'<\s*1\s*million', 0), (r'>\s*10\s*million', 3), (r'\b1\s*-\s*5\s*million', 1),
                     (r'\b5\s*-\s*10\s*million', 2)]:
        if re.search(pat, t):
            classes.add(POP_CLASSES[cls])
            t = re.sub(pat, ' ', t)
    if re.search(r'(just )?under 1 million', t):
        classes.add(POP_CLASSES[0])
        t = re.sub(r'(just )?under 1 million', ' ', t)
    t = re.sub(r'\(\d{4}\)', ' ', t)                  # census years
    # 'a - b M': the population of the smallest and the largest city, both in millions
    for a, b in re.findall(r'(\d[\d.,]*)\s*-\s*(\d[\d.,]*)\s*(?:mio|million|mil\b|mil\.|m\b)', t):
        for num in (a, b):
            classes.add(_pop_class(float(num.replace(',', '.')) * 1e6))
    t = re.sub(r'(\d[\d.,]*)\s*-\s*(\d[\d.,]*)\s*(?:mio|million|mil\b|mil\.|m\b)', ' ', t)
    for num, unit in re.findall(r'(\d[\d.,]*)\s*(mio|million|mil\b|mil\.|m\b)?', t):
        if unit:                                       # decimal number in millions, ',' or '.' as decimal mark
            value = float(num.replace(',', '.').rstrip('.')) * 1e6
        else:                                          # integer count, ',' or '.' as thousands separator
            digits = re.sub(r'[.,]', '', num)
            if not digits or len(digits) < 4:
                continue
            value = float(digits)
        classes.add(_pop_class(value))
    if not classes:
        return NOT_CODABLE
    return ' & '.join(c for c in POP_CLASSES if c in classes)


def code_yes_no(text):
    for cat, pats in YES_NO.items():
        if _any(pats, text):
            return cat
    return NOT_CODABLE


def code_circularity(text):
    """Return (three-category value, collapsed value)."""
    for cat, pats in CIRCULARITY:
        if _any(pats, text):
            return cat, ('not mentioned' if cat == 'no' else 'mentioned')
    if text.strip():
        return NOT_CODABLE, 'mentioned'
    return NOT_CODABLE, NOT_CODABLE

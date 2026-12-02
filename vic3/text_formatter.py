import re
import sys
from functools import cached_property

from common.paradox_lib import AdvancedEntity, NameableEntity
from common.paradox_parser import Tree
from common.wiki import WikiTextFormatter
from vic3.vic3_file_generator import vic3game, Vic3FileGenerator
from vic3.vic3lib import Vic3AdvancedEntity


class Vic3WikiTextFormatter(WikiTextFormatter):

    def __init__(self):
        self.parser = vic3game.parser

    def format_localization_text(self, text: str, concepts_in_same_article: list[str] = None):
        """

        @param text: the text which should be formatted
        @param concepts_in_same_article: these strings will use a link starting with #
        """
        if concepts_in_same_article is None:
            concepts_in_same_article = []
        previous_text = None
        # some concept localizations use other localizations themselves.
        # So we replace till nothing changes anymore (and hope that there is no loop)
        while previous_text != text:
            previous_text = text
            # the next line doesn't really fit here, but it has to be done early,
            # because it matches the [concept] formating which comes afterwards
            text = text.replace('[Nbsp]', '&nbsp;')
            text = re.sub(
                r"(?<!\[)\[\s*(Concept\s*\(\s*')?(?P<concept_name>[^]|']*)('\s*,\s*'(?P<concept_display_string>[^']*)'\s*\))?\s*(?P<formatting>\|[leE])?\s*](?!])",
                # r"\[\s*Concept\s*\(\s*'(?P<concept_name>[^]']*)('\s*,\s*'(?P<concept_display_string>[^']*)'\s*\))?\s*(?P<formatting>\|[l])?\s*]",
                self.get_concept_link, text)
            text = self.resolve_nested_localizations(text)
            text = self.apply_localization_formatting(text)
        def make_relative_links(match: re.Match):
            target = match.group(1)
            if match.group(2) is not None:
                link_name = match.group(2).removeprefix('|')
            else:
                link_name = target
            if target in concepts_in_same_article:
                return f'[[#{target}|{link_name}]]'
            elif target == link_name:
                return f'[[{link_name}]]'
            else:
                return f'[[{target}|{link_name}]]'

        text = re.sub(r'\[\[([^]|]+)(\|[^]]+)?]]', make_relative_links,
                      text)
        return text

    def _apply_formatting_markers(self, format_key: str, text: str) -> str:
        replacements = {'p': '{{{{green|{}}}}}',
                        'g': '{{{{green|{}}}}}',
                        'n': '{{{{red|{}}}}}',
                        'r': '{{{{red|{}}}}}',
                        'negative_value': '{{{{red|{}}}}}',
                        'bold': "'''{}'''",
                        'b': "'''{}'''",
                        'italic': "''{}''",
                        'tooltippable': '{}',
                        'l': "''{}''",  # L underlines text, we use italics instead
                        'v': '{}',  # white
                        'w': '{}',  # white
                        't': '{}',  # tooltip_label
                        'f': '{}',  # flavor
                        'y': '{}',  # zero_value / white
                        'z': '{}',  # zero_value / white
                        'e': '{}',  # explanation_link in ck3 / TODO: this is normally blue, but we don't want to make it blue if it is a normal link, because they are already blue
                        'indent_newline:2': '\n&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{}',
                        'indent_newline:3': '\n&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{}',
                        'indent_newline:4': '\n&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{}',
                        }
        if format_key == 'U':  # overrides l
            return self.uc_first(text)
        if format_key == 'l':  # not L. That's why we don't do format_key.lower() before
            return self.lc_first(text)
        if format_key.lower() not in replacements:
            Vic3FileGenerator.warn('ignoring unknown formatting marker {} in "{}"'.format(format_key, text))
            return text
        else:
            return replacements[format_key.lower()].format(text)

    def _replace_icons(self, match: re.Match) -> str:
        icon_key = match.group(1).lower()
        replacements = {'aut': 'authority',
                        'bur': 'bureaucracy',
                        'construction': 'construction',
                        'ship_construction': 'ship_construction',
                        'green_checkmark_box': 'yes',
                        'inf': 'influence',
                        'information': 'info',
                        'innovation': 'innovation',
                        'convoys': 'convoys',
                        # pop types
                        'academics': 'academics',
                        'aristocrats': 'aristocrats',
                        'bureaucrats': 'bureaucrats',
                        'capitalists': 'capitalists',
                        'clergymen': 'clergymen',
                        'clerks': 'clerks',
                        'engineers': 'engineers',
                        'farmers': 'farmers',
                        'laborers': 'laborers',
                        'machinists': 'machinists',
                        'officers': 'officers',
                        'peasants': 'peasants',
                        'shopkeepers': 'shopkeepers',
                        'slaves': 'slaves',
                        'soldiers': 'servicemen',
                        # goods
                        'aeroplanes': 'aeroplanes',
                        'ammunition': 'ammunition',
                        'artillery': 'artillery',
                        'automobiles': 'automobiles',
                        'clippers': 'clippers',
                        'clothes': 'clothes',
                        'coal': 'coal',
                        'coffee': 'coffee',
                        'copper': 'copper',
                        'dye': 'dye',
                        'electricity': 'electricity',
                        'engines': 'engines',
                        'explosives': 'explosives',
                        'fabric': 'fabric',
                        'fertilizer': 'fertilizer',
                        'fine_art': 'fine art',
                        'fish': 'fish',
                        'fruit': 'fruit',
                        'furniture': 'furniture',
                        'glass': 'glass',
                        'gold': 'gold',
                        'grain': 'grain',
                        'groceries': 'groceries',
                        'hardwood': 'hardwood',
                        'ironclads': 'ironclads',
                        'iron': 'iron',
                        'lead': 'lead',
                        'liquor': 'liquor',
                        'luxury_clothes': 'luxury clothes',
                        'luxury_furniture': 'luxury furniture',
                        'manowars': 'man-o-wars',
                        'meat': 'meat',
                        'money': 'money',
                        'oil': 'oil',
                        'opium': 'opium',
                        'paper': 'paper',
                        'porcelain': 'porcelain',
                        'radios': 'radios',
                        'radio': 'radios',
                        'rubber': 'rubber',
                        'services': 'services',
                        'silk': 'silk',
                        'small_arms': 'small arms',
                        'steamers': 'steamers',
                        'steel': 'steel',
                        'sugar': 'sugar',
                        'sulfur': 'sulfur',
                        'tanks': 'tanks',
                        'tea': 'tea',
                        'telephones': 'telephones',
                        'tobacco': 'tobacco',
                        'tools': 'tools',
                        'transportation': 'transportation',
                        'wine': 'wine',
                        'wood': 'wood',
                        #new
                        'acceptance_status_1': 'acceptance_status_1',
                        'acceptance_status_2': 'acceptance_status_2',
                        'acceptance_status_3': 'acceptance_status_3',
                        'acceptance_status_4': 'acceptance_status_4',
                        'acceptance_status_5': 'acceptance_status_5',
                        'merchant_marine': 'merchant marine',
                        'warning': 'warning',
                        }
        icons_to_remove = [
            'divider_start',
            'divider_mid',
            'divider_end',
        ]
        if icon_key in icons_to_remove:
            return ''
        elif icon_key in replacements:
            return '{{icon|' + replacements[icon_key] + '}}'
        else:
            Vic3FileGenerator.warn('unknown icon {} in "{}"'.format(icon_key, match.group(0)))
            return match.group(0)

    def _replace_defines(self, match: re.Match) -> str:
        category = match.group('category')
        define = match.group('define')
        if category in self.parser.defines and define in self.parser.defines[category]:
            value = self.parser.defines[category][define]
        else:
            Vic3FileGenerator.warn(f'unknown define "{category}.{define}" in "{match.group(0)}"')
            return match.group(0)
        prefix = ''
        suffix = ''
        formatting = match.group('formatting')
        if not formatting:
            return str(value)
        formatting = formatting.lower()
        if 'k' in formatting:
            value = value / 1000
            suffix = 'K'
        elif '%' in formatting:
            value = value * 100
            suffix = '%'
        if '=' in formatting:
            if value > 0:
                prefix = '+' + prefix
            elif value < 0:
                prefix = '−' + prefix
        if 'g' in formatting:
            prefix = '{{green|' + prefix
            suffix += '}}'
        elif 'r' in formatting:
            prefix = '{{red|' + prefix
            suffix += '}}'
        elif '+' in formatting:
            if value > 0:
                prefix = '{{green|' + prefix
                suffix += '}}'
            elif value < 0:
                prefix = '{{red|' + prefix
                suffix += '}}'
        elif '-' in formatting:
            if value > 0:
                prefix = '{{red|' + prefix
                suffix += '}}'
            elif value < 0:
                prefix = '{{green|' + prefix
                suffix += '}}'
        elif 'v' in formatting:  # normally white
            prefix = "''" + prefix
            suffix += "''"

        if '5' in formatting:
            value = f'{value:.5g}'
        elif '4' in formatting:
            value = f'{value:.4g}'
        elif '3' in formatting:
            value = f'{value:.3g}'
        elif '2' in formatting:
            value = f'{value:.2g}'
        elif '1' in formatting:
            value = f'{value:.1g}'
        elif '0' in formatting:
            value = f'{value:.0f}'

        return '{}{}{}'.format(prefix, value, suffix)

    def _add_optional_localization(self, match: re.Match) -> str:
        # ingame_added are usually texts specific to the situation in the player's country
        if match.group('loc_key').endswith('ingame_added'):
            return ''
        else:
            return self.parser.localize(match.group('loc_key'))

    def apply_localization_formatting(self, text: str) -> str:
        text = re.sub(r"\[\s*(SelectLocalization|AddLocalizationIf)\s*\(\s*GetPlayer\.IsValid\s*,\s*'(?P<loc_key>[^']*)'[^]]*]",
                      self._add_optional_localization, text)

        # various special cases

        text = re.sub(r'\\n•\s*(\S)', r'\n* \1', text)
        text = re.sub(r'(&nbsp;)+\s*(\n|\\n)', r'\2', text)
        text = re.sub(r'(\\n){2,}', '\n\n', text)
        text = re.sub(r'\\n(?!\*)', '<br />', text)
        text = text.replace(r"\\'", "'")

        # to support nested formatting, we loop as long as something changes
        previous_text = None
        new_text = text
        while previous_text != new_text:
            previous_text = new_text
            # only matches the inner formatting. The others will be done in future loops
            new_text = re.sub(r'#(\S+) ([^#]+)#!', lambda match: self._apply_formatting_markers(match.group(1), match.group(2)), previous_text)

        text = re.sub(r'@([^!]*)!', self._replace_icons, new_text)
        text = re.sub(r"\[\s*Get[a-zA-Z_]+\s*\(\s*'([^']+)'\s*\).GetTextIcon\s*]", self._replace_icons, text)
        text = re.sub(r"\[\s*GetDefine\s*\(\s*'(?P<category>[^']*)'\s*,\s*'(?P<define>[^']*)'\s*\)\s*(\|\s*(?P<formatting>[-vVgGrRyYK012345+=%W]+))?\s*]",
                      self._replace_defines, text)
        text = re.sub(r"\[\s*Get[a-zA-Z_]+\s*\(\s*'(?P<loc_key>[^']+)'\s*\).GetName(?:NoFormatting)?\s*]",
                      lambda match: self.parser.localize(match.group('loc_key')), text)
        text = re.sub(r"\[\s*GetLawType\s*\(\s*'(?P<law_key>[^']+)'\s*\).GetGroup.GetName(?:NoFormatting)?\s*]",
                      lambda match: self.parser.laws[match.group('law_key')].group.display_name, text)
        text = re.sub(r"\[\s*GetInterestGroupVariant\s*\(\s*'(?P<ig_key>[^']+)'\s*,\s*GetPlayer\s*\).GetNameWithCountryVariant\s*]",
                      lambda match: self.parser.interest_groups[match.group('ig_key')].display_name, text)
        return text

    def resolve_nested_localizations(self, text: str, seen_keys = None) -> str:
        if seen_keys is None:
            seen_keys = set()
        def resolve_replacement(match: re.Match) -> str:
            key_to_replace = match.group(1)
            if key_to_replace in seen_keys:
                print(f'Recursive localisation "{key_to_replace}" when resolving "{text}"', file=sys.stderr)
                return key_to_replace
            return  self.resolve_nested_localizations(self.parser.localize(key_to_replace), seen_keys | {key_to_replace})
        previous_text = None
        new_text = text
        # some localizations use other localizations themselves.
        # so we replace till nothing changes anymore (and hope that there is no loop)
        while previous_text != new_text:
            previous_text = new_text
            new_text = re.sub(r'\$([^$]*?)(\|q)?\$', resolve_replacement, previous_text)
            new_text = re.sub(r"\[Localize\('([^']+)'\)]", resolve_replacement, new_text, flags=re.IGNORECASE)

        return new_text

    def get_concept_link(self, match: re.Match) -> str:
        concept_name = match.group('concept_name')
        link = self.localize_concept_name(concept_name)
        display_str = match.group('concept_display_string')
        if display_str is None:
            display_str = link
        else:
            display_str = self.resolve_nested_localizations(display_str)
        if match.group('formatting') == '|l':
            display_str = display_str[0].lower() + display_str[1:]
        # if display_str == link:
        #     return f'[[{link}]]'
        # else:
        #     return f'[[{link}|{display_str}]]'
        return f'[[#{link}|{display_str}]]'


    def strip_formatting(self, text, strip_newlines=False, strip_bold = False, strip_italics = False):
        return super().strip_formatting(self.format_localization_text(text, []), strip_newlines, strip_bold, strip_italics)

    def localize_concept_name(self, concept_name):
        return self.parser.localize(concept_name)

    def format_conditions(self, conditions: Tree, indent: int = 1):
        if not conditions:
            return ''
        result = []
        for key, value in conditions.iterate_with_duplicates():
            result.append(self.format_key_value_pair(key, value, indent))
        return self.create_wiki_list(result, indent)

    def format_key_for_compound_statement(self, key):
        key_mappings = {
            'OR': 'Any of',
            'NOR': 'None of',
            'AND': 'All of',
            'NAND': 'Not all of',
            'NOT': 'Not',
        }
        if key in key_mappings:
            return key_mappings[key]
        else:
            # print(f'Notice: Unhandled compound key "{key}"')
            return key

    @cached_property
    def entities_with_prefix(self):
        return {'law_type:' + law.name: law for law in self.parser.laws.values()}

    def format_simple_statement(self, key, value):
        mapping = {
            'has_converting_pops': f'{"Has" if value else "does not have"} converting pops',
            'has_assimilating_pops': f'{"Has" if value else "does not have"} assimilating pops',
            'is_isolated_from_market': f'Is {"" if value else "not "}an isolated state',
            'has_decree': ('Has the decree {value}', self.parser.decrees),
            'has_law': ('Has the law {value}', self.entities_with_prefix)
        }
        if key in mapping:
            if isinstance(mapping[key], str):
                return mapping[key]
            else:
                value = mapping[key][1][value]
                value = self.format_RHS(value)
                return mapping[key][0].format(value=value)
        else:
            return f'{key}: {self.format_RHS(value)}'

    def format_key_value_pair(self, key: str, value, indent):

        if isinstance(value, Tree):
            return self.format_key_for_compound_statement(key) + ':' + self.format_conditions(value, indent + 1)
        elif isinstance(value, list):
            return self.create_wiki_list([self.format_key_value_pair(key, inner_value, indent + 1) for inner_value in value], indent)
        elif isinstance(value, AdvancedEntity):
            return self.format_simple_statement(key, value.get_wiki_link_with_icon())
        # elif isinstance(value, (int, float, str)):
        else:
            return self.format_simple_statement(key, value)

    def format_RHS(self, value) -> str:
        if isinstance(value, str) and ':' in value:
            typ, value_without_prefix = value.split(':')
            match typ:
                case 'c':
                    value = self.parser.countries[value_without_prefix]
                case 's':
                    value = self.parser.states[value_without_prefix]
                case 'rel':
                    value = self.parser.religions[value_without_prefix]
                case 'sr':
                    value = self.parser.strategic_regions[value_without_prefix]
                case 'cu':
                    value = self.parser.cultures[value_without_prefix]
        if isinstance(value, Vic3AdvancedEntity):
            value = value.get_wiki_link_with_icon()
        elif isinstance(value, NameableEntity):
            value = value.display_name

        return value

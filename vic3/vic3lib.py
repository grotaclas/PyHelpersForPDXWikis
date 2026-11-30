"""This module contains many classes which represent Victoria 3 game entities.

Most of them are subclasses of NameableEntity which provides a name and display name or of AdvancedEntity
which adds a description, icon, modifiers and required technologies(not all subclasses use all of these)"""
import inspect
import re
from functools import cached_property
from operator import attrgetter

from common.paradox_lib import NameableEntity, PdxColor, AdvancedEntity, Modifier, ModifierType
from common.paradox_parser import Tree
from vic3.game import vic3game


class Vic3AdvancedEntity(AdvancedEntity):
    """Adds various extra fields. Not all of them are used by all subclasses"""

    required_technologies: list['Technology'] = []


class Vic3ModifierType(ModifierType):

    @cached_property
    def display_name(self) -> str:
        display_name = super().display_name
        if display_name == self.name:
            # modifiers which are named like state_catholic_standard_of_living_add
            sol = re.fullmatch(r'state_([^ ]*)_standard_of_living_add', self.name)
            acpt = re.fullmatch(r'country_([^ ]*)_cultural_acceptance_add', self.name)
            ferv = re.fullmatch(r'country_fervor_target_([^ ]*)_add', self.name)
            if sol:
                pop = sol.group(1)
                pop_loc = self.parser.localize(pop)
                display_name = f'Standard of Living for {pop_loc} Pops'
            if acpt:
                pop = acpt.group(1)
                pop_loc = self.parser.localize(pop)
                display_name = f'Acceptance of {pop_loc} Culture'
            if ferv:
                pop = ferv.group(1)
                pop_loc = self.parser.localize(pop)
                display_name = f'Proportional Fervor for the {pop_loc} Culture'
        return display_name

    @cached_property
    def description(self) -> str:
        description = super().description
        if description == self.name + '_desc':
            # modifiers which are named like state_catholic_standard_of_living_add
            sol = re.fullmatch(r'state_([^ ]*)_standard_of_living_add', self.name)
            acpt = re.fullmatch(r'country_([^ ]*)_cultural_acceptance_add', self.name)
            ferv = re.fullmatch(r'country_fervor_target_([^ ]*)_add', self.name)
            if sol:
                description = self.parser.localize('state_standard_of_living_add_desc')
            if acpt:
                pop = acpt.group(1)
                pop_loc = self.parser.localize(pop)
                if description == self.name + '_desc':
                    description = f"A bonus or penalty to acceptance of {pop_loc}"
            if ferv:
                pop = ferv.group(1)
                pop_loc = self.parser.localize(pop)
                if description == self.name + '_desc':
                    description = f"A bonus or penalty to the fervor of {pop_loc}, to be proportioned according the percentage of the {pop_loc} Pops that reside in the affected Country."
        return description


class NamedModifier(Vic3AdvancedEntity):
    """Modifier describes several related concepts.
    This class is for entities from the common/modifiers folder which groups together multiple modifiers and
    gives them a name, icon and description
    For the individual modifiers see the class Modifier
    For the possible types of these modifiers see ModifierType"""

    def format_for_wiki(self, time_limit_weeks: int = None) -> str:
        # @TODO: upload icons to the wiki and add them here
        return "Modifier ''“{}”''{} giving:\n* {}".format(
                                                       self.display_name,
                                                       ' for {} weeks'.format(time_limit_weeks) if time_limit_weeks is not None else '',
                                                       '\n* '.join([modifier.format_for_wiki() for modifier in self.modifier]))


class StateResource:
    """Resources available in state regions"""
    def __init__(self, building: str, amount: int = 0, undiscovered_amount: int = 0, is_arable: bool = False,
                 is_capped: bool = False, is_discoverable: bool = False):
        self.building = building
        self.amount = amount
        self.undiscovered_amount = undiscovered_amount
        self.is_arable = is_arable
        self.is_capped = is_capped
        self.is_discoverable = is_discoverable

    def get_max_amount(self):
        return self.amount + self.undiscovered_amount


class State(NameableEntity):
    """State regions"""
    id: int
    arable_land: int = 0
    # arable_resources: list[str]
    # capped_resources: Tree
    provinces: list[str]
    resources: dict[str, StateResource] = {}
    subsistence_building: str
    traits: list['StateTrait'] = []
    owners: list[str]
    homelands: list[str]

    def get_strategic_region(self):
        return vic3game.parser.state_to_strategic_region_map[self.name]
    
    def get_geographic_regions(self) -> list:
        return vic3game.parser.state_to_geographic_region_map.get(self.name, [])

    def is_water(self):
        return self.get_strategic_region().is_water


class StateTrait(Vic3AdvancedEntity):
    """State traits"""
    def __init__(self, name: str, display_name: str,
                 disabling_technologies: list['Technology'] = None,
                 required_techs_for_colonization: list['Technology'] = None, **kwargs):
        kwargs['required_technologies'] = disabling_technologies + required_techs_for_colonization
        super().__init__(name, display_name, **kwargs)
        self.disabling_technologies = disabling_technologies
        self.required_techs_for_colonization = required_techs_for_colonization

    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    @cached_property
    def states(self) -> list[State]:
        return [state for state in vic3game.parser.states.values() if self in state.traits]


class StrategicRegion(NameableEntity):
    """Strategic regions"""
    states: list[State]
    is_water = False

    @cached_property
    def countries(self) -> list['Country']:
        all_countries = vic3game.parser.countries
        return sorted({all_countries[country] for state in self.states for country in state.owners}, key=attrgetter('display_name'))

class GeographicRegion(NameableEntity):
    """Geographic regions"""
    states: list[State]
    regions: list[StrategicRegion]
    short_key: str = ""

    @cached_property
    def countries(self) -> list['Country']:
        all_countries = vic3game.parser.countries
        region_countries = []
        {region_countries.append(country) for region in self.regions for state in region.states for country in state.owners}
        {region_countries.append(country) for state in self.states for country in state.owners if country not in region_countries}
        return sorted({all_countries[country] for country in region_countries}, key=attrgetter('display_name'))

class Country(NameableEntity):
    """Countries"""

    def __init__(self, tag: str, display_name: str, color: PdxColor, country_type: str, tier: str, capital_state: State,
                 cultures: list['Culture'], religion: 'Religion'):
        super().__init__(tag, display_name)
        self.tag = tag
        self.color = color
        self.type = country_type
        self.tier = tier
        self.capital_state = capital_state
        self.cultures = cultures
        self.religion = religion

    def exists(self):
        """exists at the start of the game"""
        return self.tag in vic3game.parser.existing_tags

    def is_formable(self):
        return self.tag in vic3game.parser.formable_tags

    def is_effect_formable(self):
        return self.tag in vic3game.parser.effect_formable_tags

    def is_releasable(self):
        return self.tag in vic3game.parser.releasable_tags

    def is_effect_releasable(self):
        return self.tag in vic3game.parser.effect_releasable_tags
    
    def is_decentralized(self):
        return self.type == 'decentralized'

    def get_wiki_link_with_icon(self):
        return '{{flag|' + self.display_name + '}}'

    #TBD functions
    #def starting_laws(self):
    #    return vic3game.parser.starting_laws[self.name] if self.exists else {}
    
    #def starting_technology(self):
    #    return vic3game.parser.starting_technology[self.name] if self.exists else {}

class Culture(Vic3AdvancedEntity):
    """Cultures"""
    color: PdxColor
    religion: 'Religion'
    heritage: str
    language: str
    
class LawGroup(NameableEntity):
    """Law groups"""
    laws: list['Law']
    law_category_wiki_pages = {
        'power_structure': 'Power structure laws',
        'economy': 'Economy laws',
        'human_rights': 'Human rights laws'
    }

    def __init__(self, name: str, display_name: str, law_group_category: str):
        super().__init__(name, display_name)
        self.law_group_category = law_group_category
        self.laws = []

    def add_law(self, law: 'Law'):
        self.laws.append(law)

    def get_wiki_page(self) -> str:
        return self.law_category_wiki_pages[self.law_group_category]


class Law(Vic3AdvancedEntity):
    """Laws"""
    group: LawGroup = None
    category: str = None
    unlocking_laws: list['Law'] = None
    disallowing_laws: list['Law'] = None
    parent: 'Law' = None
    can_enact: Tree = None
    is_visible: Tree = None
    on_enact: Tree = None
    on_activate: Tree = None
    on_deactivate: Tree = None
    institution: 'Institution' = None
    institution_modifier: dict[str, list[Modifier]] = {}

    def get_wiki_page_name(self) -> str:
        return self.group.get_wiki_page()

    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()


class Amendment(Vic3AdvancedEntity):
    """Amendments"""
    parent: Law = None
    allowed_laws: list['Law'] = []
    institution: 'Institution' = None
    #modifier: dict[str, list[Modifier]] = {}
    institution_modifier: list[Modifier] = []
    sponsor_modifier: list[Modifier] = []
    possible: Tree = None
    on_activate: Tree = None
    on_deactivate: Tree = None
    would_sponsor: Tree = None
    can_repeal: Tree = None
    

class Technology(Vic3AdvancedEntity):
    """Technologies"""
    wiki_pages = {'production': 'Production technology', 'military': 'Military technology', 'society': 'Society technology'}

    category: str
    era: int

    def get_unlocks(self):
        return vic3game.parser.technology_unlocks[self.name]

    def get_wiki_filename_prefix(self):
        return 'Invention'

    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    def get_wiki_page_name(self) -> str:
        return self.wiki_pages[self.category]


class BuildingGroup(NameableEntity):
    """Building groups"""
    parent_group: 'BuildingGroup' = None
    category: str = None
    always_possible: bool = False
    economy_of_scale: bool = False
    is_subsistence: bool = False
    auto_place_buildings: bool = False
    capped_by_resources: bool = False
    discoverable_resource: bool = False
    depletable_resource: bool = False
    can_use_slaves: bool = False
    land_usage: str = None
    cash_reserves_max: int = 0
    stateregion_max_level: bool = False
    urbanization: int = 0
    min_hiring_rate: float = None  # filled from NDefines::NEconomy::DEFAULT_MIN_HIRING_RATE by the parser
    max_hiring_rate: float = None  # filled from NDefines::NEconomy::DEFAULT_MAX_HIRING_RATE by the parser
    proportionality_limit: float = None  # filled from NDefines::NEconomy::EMPLOYMENT_PROPORTIONALITY_LIMIT
    hires_unemployed_only: bool = False
    infrastructure_usage_per_level: int = 0
    fired_pops_become_radical: bool = True
    pays_taxes: bool = True
    is_government_funded: bool = False
    created_by_trade_routes: bool = False
    subsidized: bool = False
    is_military: bool = False
    default_building: str = None
    ignores_productivity_when_hiring: bool = False
    min_productivity_to_hire: float = 0
    owns_other_buildings: bool = False
    always_self_owning: bool = False
    has_trade_revenue: bool = False
    company_headquarter: bool = False
    regional_company_headquarter: bool = False
    self_investment_chance_modifier: bool = False
    builds_ships: bool = False
    reserves_arable_land: bool = False

    def __init__(self, name: str, display_name: str, parent_group: 'BuildingGroup' = None, **kwargs):
        super().__init__(name, display_name)
        for attribute in inspect.get_annotations(BuildingGroup):
            if attribute in kwargs:
                setattr(self, attribute, kwargs[attribute])
            elif (parent_group is not None) and hasattr(parent_group, attribute):
                setattr(self, attribute, getattr(parent_group, attribute))
        self.parent_group = parent_group

    def has_sub_groups(self) -> bool:
        """We assume that default_building means that we are at the lowest level"""
        return self.default_building is None


class Building(Vic3AdvancedEntity):
    """Buildings"""
    building_group: BuildingGroup
    production_method_groups: list[str] = None
    required_construction: int = None
    unique: bool = False
    enable_air_connection: bool = False
    downsizeable: bool = True
    has_max_level: bool = False
    buildable: bool = True
    ignore_stateregion_max_level: bool = False
    canal: str = None
    expandable: bool = True
    location: State = None

    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    def get_wiki_page_name(self) -> str:
        if self.unique:
            return 'Unique building'
        else:
            return 'List of buildings'

    @cached_property
    def production_methods(self) -> list['ProductionMethod']:
        return [pm for pm in vic3game.parser.production_methods.values() if self in pm.buildings]

    @cached_property
    def building_groups_names_with_parents(self) -> list[str]:
        group_names = []
        bg = self.building_group
        while bg is not None:
            group_names.append(bg.name)
            bg = bg.parent_group
        return group_names


class ProductionMethodGroup(Vic3AdvancedEntity):
    """PMGs"""
    production_methods: list[str] = None


class ProductionMethod(Vic3AdvancedEntity):
    """PMs"""
    building_modifiers: dict[str, list[Modifier]] = {}
    country_modifiers: dict[str, list[Modifier]] = {}
    state_modifiers: dict[str, list[Modifier]] = {}
    timed_modifiers: list[NamedModifier] = []
    disallowing_laws: list[Law] = []
    unlocking_laws: list[Law] = []
    unlocking_production_methods: list['ProductionMethod'] = []
    unlocking_religions: list['Religion'] = []
    unlocking_principles: list['Principle'] = []
    unlocking_geographic_regions: list['GeographicRegion'] = []
    unlocking_company_categories: list[str] = []
    replacement_if_valid: 'ProductionMethod' = None

    @cached_property
    def groups(self) -> list[ProductionMethodGroup]:
        return [group for group in vic3game.parser.production_method_groups.values()
                if self.name in group.production_methods]

    @cached_property
    def buildings(self) -> list[Building]:
        group_names = {group.name for group in self.groups}
        return [building for building in vic3game.parser.buildings.values()
                if not group_names.isdisjoint(set(building.production_method_groups))]

    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    def get_wiki_filename_prefix(self) -> str:
        return 'Method'

    def get_wiki_page_name(self) -> str:
        return 'List of production methods'


class Decree(Vic3AdvancedEntity):
    """Decrees"""
    cost: int = 0
    valid: Tree = None  # old
    country_trigger: Tree = None
    state_trigger: Tree = None
    unlocking_laws: list[Law] = []  # currently unused

    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    def get_wiki_page_name(self) -> str:
        return 'Decrees'


class DiplomaticAction(Vic3AdvancedEntity):
    """Diplo actions"""
    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    def get_wiki_page_name(self) -> str:
        return 'Diplomatic actions'

    def get_wiki_filename(self) -> str:
        return f'Diplomacy {self.display_name.lower()}.png'

class TreatyArticle(Vic3AdvancedEntity):
    """Treaty articles"""
    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    def get_wiki_page_name(self) -> str:
        return 'Treaty'

    def get_wiki_filename(self) -> str:
        return f'Treaty {self.display_name.lower()}.png'


class Party(Vic3AdvancedEntity):
    """Political parties"""
    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()

    def get_wiki_page_name(self) -> str:
        return 'Political party'


class Ideology(Vic3AdvancedEntity):
    """Ideologies"""
    character_ideology: bool = False
    priority: int = 0
    show_in_list: bool = True
    leader_weight: Tree
    #possible: Tree
    law_approvals: dict[Law, str]


class Movement(Vic3AdvancedEntity):
    """Political movements"""
    #creation_trigger: Tree
    character_ideologies: dict[Ideology, str]


class InterestGroup(Vic3AdvancedEntity):
    """IGs"""
    def get_wiki_link_with_icon(self) -> str:
        return self.get_wiki_icon() + ' ' + self.display_name


class MobilizationOption(Vic3AdvancedEntity):
    possible: Tree
    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()


class Unit(Vic3AdvancedEntity):
    """Military units"""
    max_manpower: int
    battle_modifier: dict[str, list[Modifier]] = {}
    upkeep_modifier: dict[str, list[Modifier]] = {}
    formation_modifier: dict[str, list[Modifier]] = {}
    conscript_peasant_levies: bool = False
    upgrades: list['Unit'] = []
    group: 'UnitGroup' = None
    combat_unit_image: Tree
    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()


class UnitGroup(Vic3AdvancedEntity):
    units: list['Unit']
    unit_type_wiki_pages = {
        'army': 'Land warfare',
        'navy': 'Naval warfare',
    }

    def __init__(self, name: str, display_name: str, unit_group_type: str):
        super().__init__(name, display_name)
        self.unit_group_type = unit_group_type
        self.units = []

    def add_unit(self, unit: 'Unit'):
        self.units.append(unit)

    def get_wiki_icon(self, size: str = '') -> str:
        return self.get_wiki_file_tag()
    
    def get_wiki_page(self) -> str:
        return self.unit_type_wiki_pages[self.unit_group_type]
    

class PopType(Vic3AdvancedEntity):
    display_name_without_icon: str


class Achievement(Vic3AdvancedEntity):
    possible: Tree
    happened: Tree

    def get_wiki_page_name(self) -> str:
        return 'Achievements'


class Character(NameableEntity):
    """Characters"""
    first_name: str = ''
    last_name: str = ''
    country: Country = None
    female: bool = False
    culture: str = ''
    age: int
    birth_date: str
    dna: str = ''
    religion: str = ''
    interest_group: InterestGroup = None
    ideology: str = ''
    traits: list[str] = []
    commander_rank: str = None
    hq: str
    ruler: bool = False
    heir: bool = False
    ig_leader: bool = False
    is_admiral: bool = False
    is_general: bool = False
    is_agitator: bool = False
    noble: bool = False
    dlc: str = ''
    template: 'Character' = None
    is_template: bool = False
    historical: bool = False

    agitator_usage: Tree = None
    commander_usage: Tree = None
    interest_group_leader_usage: Tree = None

    start: str = None
    end: str = None

    def __init__(self, name: str, display_name: str, **kwargs):
        if 'template' in kwargs:
            kwargs = vars(kwargs['template']) | kwargs
            del kwargs['name']
            del kwargs['display_name']
        if 'first_name' in kwargs:
            display_name = kwargs['first_name'] + ' ' + kwargs['last_name']
        super().__init__(name, display_name, **kwargs)

    def get_roles(self) -> list[str]:
        return [role for role, has_role in {
            'Ruler': self.ruler,
            'Heir': self.heir,
            'Politician': self.ig_leader or self.interest_group_leader_usage,
            'Undefined commander role(possible bug?)': self.commander_usage and ('role' not  in self.commander_usage or self.commander_usage['role'] not in ('general', 'admiral')),
            'General': self.is_general or (self.commander_usage and 'role' in self.commander_usage and self.commander_usage['role'] == 'general'),
            'Admiral': self.is_admiral or (self.commander_usage and 'role' in self.commander_usage and self.commander_usage['role'] == 'admiral'),
            'Agitator': self.is_agitator or self.agitator_usage,
        }.items() if has_role]

    @cached_property
    def availability(self) -> str:
        result = ''
        if self.start is not None:
            result = self.start
        if self.end is not None:
            result = f'{result} - {self.end}'
        return result

class CharacterRole(Vic3AdvancedEntity):
    type: str = ''
    priority: int
    auto_assigned: bool = False
    can_be_interest_group_leader: bool = True
    career_length: Tree = None
    on_career_end: Tree = None
    should_use_title_in_name: bool = False
    title_format: str = 'from_name'
    title_preposition: str = "PREP_IN"
    spawn_characters_to_pool: bool = False
    character_modifier: dict[str, list[Modifier]] = {}

class PrincipleGroup(Vic3AdvancedEntity):
    blocking_identity: str = None
    primary_for_identity: str = None
    unlocking_identity: str = None
    levels: list[str]


class Principle(Vic3AdvancedEntity):
    ai_weight: Tree
    allows_foreign_investment_in_lower_rank: bool
    background: str
    incompatible_with: str
    institution: str
    institution_modifier: Tree
    leader_modifier: Tree
    member_modifier: Tree
    non_leader_modifier: Tree
    possible: Tree
    power_bloc_modifier: Tree
    remainder: list
    visible: Tree

    group: PrincipleGroup
    level: int


class Religion(Vic3AdvancedEntity):
    """Religions"""
    traits: list[str]
    taboos: list[str]

class Institution(Vic3AdvancedEntity):
    pass
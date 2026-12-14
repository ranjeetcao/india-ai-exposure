"""Approximate SOC-2018 (6-digit) -> ISCO-08 sub-major group (2-digit) mapping.
Authored by hand from the published structure of both classifications. It is an
approximation, not the official BLS crosswalk. Exact-code overrides come first,
then longest-prefix rules."""
import re


EXACT = {
 # management
 "11-1011":"11","11-1021":"12","11-1031":"11",
 "11-3021":"13","11-3051":"13","11-3061":"13","11-3071":"13",
 "11-9013":"61","11-9021":"13","11-9031":"13","11-9032":"13","11-9033":"13","11-9039":"13",
 "11-9041":"13","11-9051":"14","11-9071":"14","11-9072":"14","11-9081":"14","11-9111":"13",
 "11-9121":"12","11-9131":"13","11-9141":"33","11-9151":"13","11-9161":"13","11-9171":"14",
 "11-9179":"14","11-9199":"13",
 # business ops
 "13-1011":"33","13-1021":"33","13-1022":"33","13-1023":"33","13-1031":"33","13-1032":"33",
 "13-1041":"33","13-1051":"33","13-1121":"33",
 # finance
 "13-2011":"24","13-2020":"33","13-2022":"33","13-2023":"33","13-2031":"24","13-2041":"33",
 "13-2051":"24","13-2052":"24","13-2053":"33","13-2054":"24","13-2061":"24","13-2071":"33",
 "13-2072":"33","13-2081":"33","13-2082":"33","13-2099":"24",
 # computer support -> ICT technicians
 "15-1231":"35","15-1232":"35",
 # arts & media
 "27-1023":"73","27-1025":"34","27-1026":"34","27-3031":"24",
 "27-4021":"34",
 # legal support
 "23-2093":"34","23-2011":"34","23-2099":"34",
 # education & library
 "25-4031":"44","25-9042":"53","25-9043":"53","25-9044":"23","25-9045":"53","25-9049":"53",
 # healthcare support
 "31-9094":"33","31-9096":"51",
 # food
 "35-1011":"34","35-1012":"51","35-2021":"94","35-3011":"51","35-3023":"52","35-3031":"51",
 "35-3041":"51","35-9011":"94","35-9021":"94","35-9031":"42","35-9099":"94",
 # cleaning & grounds
 "37-1011":"51","37-1012":"51","37-2011":"91","37-2012":"91","37-2019":"91","37-2021":"75",
 "37-3011":"92","37-3012":"92","37-3013":"62","37-3019":"92",
 # personal care
 "39-3011":"42","39-3012":"42","39-3019":"42","39-3031":"96","39-3091":"96","39-3092":"96",
 "39-3093":"96","39-3099":"96","39-6011":"96","39-6012":"42","39-9011":"53","39-9031":"34",
 "39-9032":"34","39-9041":"51",
 # sales
 "41-3011":"33","41-3021":"33","41-3031":"33","41-3041":"42","41-3091":"33",
 "41-4011":"24","41-4012":"33","41-9021":"33","41-9022":"33","41-9031":"24","41-9091":"95",
 # office & admin
 "43-1011":"33","43-3011":"42","43-3041":"42","43-3071":"42",
 "43-4011":"43","43-4021":"44","43-4031":"44","43-4071":"44","43-4121":"44","43-4131":"43",
 "43-4151":"43","43-4161":"44",
 "43-5021":"96","43-5041":"96","43-5051":"44","43-5052":"44","43-5053":"44",
 "43-6011":"33","43-6012":"33","43-6013":"33","43-6014":"41",
 "43-9041":"43","43-9051":"44","43-9081":"44","43-9111":"43",
 # farming
 "45-2011":"31","45-2021":"61","45-2041":"92","45-2091":"83","45-2092":"92","45-2093":"92","45-2099":"92",
 # construction & extraction
 "47-2061":"93","47-2071":"83","47-2072":"83","47-2073":"83","47-2111":"74","47-2211":"72",
 "47-2221":"72","47-2231":"74","47-4011":"31","47-4021":"74","47-4051":"93",
 "47-5011":"81","47-5012":"81","47-5013":"81","47-5022":"83","47-5023":"81","47-5032":"75",
 "47-5041":"81","47-5043":"81","47-5044":"81","47-5049":"81","47-5051":"81","47-5071":"93","47-5081":"93","47-5099":"81",
 # installation & repair
 "49-9021":"71","49-9031":"74","49-9051":"74","49-9052":"74","49-9061":"73","49-9062":"73",
 "49-9063":"73","49-9064":"73","49-9069":"73","49-9081":"74","49-9091":"74","49-9092":"75",
 "49-9095":"71","49-9097":"74","49-9098":"93","49-9045":"71",
 # production
 "51-1011":"31","51-3011":"75","51-3021":"75","51-3022":"75","51-3023":"75",
 "51-4051":"81","51-4052":"81","51-4193":"81",
 "51-6011":"81","51-6021":"81","51-6031":"81","51-6041":"75","51-6042":"81","51-6051":"75","51-6052":"75",
 "51-6061":"81","51-6062":"81","51-6063":"81","51-6064":"81","51-6091":"81","51-6092":"75","51-6093":"75","51-6099":"81",
 "51-9061":"75","51-9071":"73","51-9081":"32","51-9082":"32","51-9083":"32","51-9123":"71","51-9124":"71",
 "51-9194":"73","51-9198":"93",
 # transport
 "53-2011":"31","53-2012":"31","53-2021":"31","53-2022":"31","53-2031":"51",
 "53-5021":"31","53-5022":"31","53-5031":"31","53-6011":"83","53-6021":"96","53-6031":"52",
 "53-6032":"72","53-6041":"31","53-6051":"31","53-6061":"51",
 "53-7061":"91","53-7062":"93","53-7063":"93","53-7064":"93","53-7065":"93",
 "53-7071":"81","53-7072":"81","53-7073":"81","53-7081":"96","53-7121":"81",
}

# Corrections from an audit of every assignment against the ILO's "ISCO-08 Structure and
# definitions" (December 2026). Each occupation is named in the ISCO-08 unit group shown, or matches its tasks, and that group
# belongs to a different two-digit group from the one the rules above give. These win over
# EXACT and PREFIX.
CORRECTED = {
 "13-1074": "33",   # Farm Labor Contractors: 3333 Employment Agents and Contractors
 "19-3051": "21",   # Urban and Regional Planners: 2164 Town and Traffic Planners
 "21-1012": "23",   # Educational, Guidance, and Career Counselors and Advisors: 2359 Teaching Professionals n.e.c. (careers advisers: 2423)
 "21-1092": "26",   # Probation Officers and Correctional Treatment Specialists: 2635 Social Work and Counselling Professionals
 "21-1094": "32",   # Community Health Workers: 3253 Community Health Workers
 "25-4013": "34",   # Museum Technicians and Conservators: 3433 Gallery, Museum and Library Technicians
 "25-4031": "34",   # Library Technicians: 3433 Gallery, Museum and Library Technicians
 "27-1014": "21",   # Special Effects Artists and Animators: 2166 Graphic and Multimedia Designers
 "27-1023": "75",   # Floral Designers: 7549 Craft and Related Workers n.e.c.
 "27-1027": "34",   # Set and Exhibit Designers: 3432 Interior Designers and Decorators
 "27-3092": "33",   # Court Reporters and Simultaneous Captioners: 3343 Administrative and Executive Secretaries
 "27-4032": "26",   # Film and Video Editors: 2654 Film, Stage and Related Directors and Producers
 "29-1124": "32",   # Radiation Therapists: 3211 Medical Imaging and Therapeutic Equipment Technicians
 "29-1292": "32",   # Dental Hygienists: 3251 Dental Assistants and Therapists
 "31-9093": "53",   # Medical Equipment Preparers: 5329 Personal Care Workers in Health Services n.e.c.
 "31-9095": "53",   # Pharmacy Aides: 5329 Personal Care Workers in Health Services n.e.c.
 "31-9097": "53",   # Phlebotomists: 5329 Personal Care Workers in Health Services n.e.c.
 "33-2021": "31",   # Fire Inspectors and Investigators: 3112 Civil Engineering Technicians (investigators: 3119)
 "33-2022": "31",   # Forest Fire Inspectors and Prevention Specialists: 3112 Civil Engineering Technicians
 "33-3021": "33",   # Detectives and Criminal Investigators: 3355 Police Inspectors and Detectives
 "33-9021": "34",   # Private Detectives and Investigators: 3411 Legal and Related Associate Professionals
 "35-2011": "94",   # Cooks, Fast Food: 9411 Fast Food Preparers
 "35-2015": "94",   # Cooks, Short Order: 9411 Fast Food Preparers
 "37-1012": "61",   # First-Line Supervisors of Landscaping, Lawn Service, and Groundskeeping Workers: 6113 Gardeners, Horticultural and Nursery Growers
 "37-3012": "75",   # Pesticide Handlers, Sprayers, and Applicators, Vegetation: 7544 Fumigators and Other Pest and Weed Controllers
 "43-5051": "42",   # Postal Service Clerks: 4211 Bank Tellers and Related Clerks
 "43-9031": "73",   # Desktop Publishers: 7321 Pre-press Technicians
 "43-9111": "33",   # Statistical Assistants: 3314 Statistical, Mathematical and Related Associate Professionals
 "45-4022": "83",   # Logging Equipment Operators: 8341 Mobile Farm and Forestry Plant Operators
 "47-1011": "31",   # First-Line Supervisors of Construction Trades and Extraction Workers: 3123 Construction Supervisors / 3121 Mining Supervisors
 "47-2011": "72",   # Boilermakers: 7213 Sheet Metal Workers
 "49-3022": "71",   # Automotive Glass Installers and Repairers: 7125 Glaziers
 "51-2041": "72",   # Structural Metal Fabricators and Fitters: 7214 Structural Metal Preparers and Erectors
 "51-4021": "81",   # Extruding and Drawing Machine Setters, Operators, and Tenders, Metal and Plastic: 8121 Metal Processing Plant Operators / 8142 Plastic Products Machine Operators
 "51-4023": "81",   # Rolling Machine Setters, Operators, and Tenders, Metal and Plastic: 8121 Metal Processing Plant Operators
 "51-4191": "81",   # Heat Treating Equipment Setters, Operators, and Tenders, Metal and Plastic: 8121 Metal Processing Plant Operators
 "51-8021": "81",   # Stationary Engineers and Boiler Operators: 8182 Steam Engine and Boiler Operators
 "51-9083": "75",   # Ophthalmic Laboratory Technicians: 7549 Craft and Related Workers n.e.c.
 "51-9161": "72",   # Computer Numerically Controlled Tool Operators: 7223 Metal Working Machine Tool Setters and Operators
 "53-1044": "51",   # First-Line Supervisors of Passenger Attendants: 5111 Travel Attendants / 5112 Transport Conductors (supervisors go with the workers supervised)
}

PREFIX = [  # checked longest-first
 ("11-2","12"),("11-3","12"),("11-9","13"),("11-","12"),
 ("13-1","24"),("13-2","24"),
 ("15-2","21"),("15-","25"),
 ("17-3","31"),("17-","21"),
 ("19-3","26"),("19-4","31"),("19-5","32"),("19-","21"),
 ("21-109","34"),("21-2011","26"),("21-2","34"),("21-","26"),
 ("23-1","26"),("23-","34"),
 ("25-4","26"),("25-","23"),
 ("27-101","26"),("27-102","21"),("27-202","34"),("27-2","26"),("27-3","26"),("27-4","35"),
 ("29-1","22"),("29-","32"),
 ("31-1","53"),("31-","32"),
 ("33-","54"),
 ("35-","51"),
 ("37-","91"),
 ("39-","51"),
 ("41-","52"),
 ("43-2","42"),("43-3","43"),("43-4","42"),("43-5","43"),("43-9","41"),("43-","41"),
 ("45-1","61"),("45-3","62"),("45-4","62"),("45-","92"),
 ("47-3","93"),("47-","71"),
 ("49-2","74"),("49-","72"),
 ("51-2","82"),("51-3","81"),("51-4","72"),("51-5","73"),("51-7","75"),("51-8","31"),("51-","81"),
 ("53-7","83"),("53-","83"),
]
PREFIX.sort(key=lambda p: -len(p[0]))

def soc_to_isco2(soc6: str):
    """The ISCO-08 two-digit group for a six-digit SOC code such as "41-2011", or None.

    None means the code has no group here: military occupations ("55-") and unknown major groups.
    A code with an O*NET suffix ("41-2011.00") is rejected, because the exact-code table would
    silently miss it and a prefix rule would answer instead.
    """
    if not re.fullmatch(r"\d\d-\d{4}", soc6):
        raise ValueError(f"not a six-digit SOC code: {soc6!r}")
    if soc6.startswith("55-"):
        return None
    if soc6 in CORRECTED:
        return CORRECTED[soc6]
    if soc6 in EXACT:
        return EXACT[soc6]
    for p, g in PREFIX:
        if soc6.startswith(p):
            return g
    return None

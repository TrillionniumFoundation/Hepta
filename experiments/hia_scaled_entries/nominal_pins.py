"""Measured ordering of the trusted fixture. Used by offline analysis only."""
REFERENCE='9b1f0195372bb1c33fc13cd4446e14864d1fd290560c0356d38058588c25f434'
CANONICAL='cc5fbd9a04e09cfcce62685daa424520e6606d707ccd8c9d35e522e5dad14281'
NAMES=(
    'composite_constructor_owner',
    'composite_constructor_render',
    'composite_function_admit',
    'composite_function_advanced',
    'composite_function_records',
    'composite_function_render',
    'composite_function_terms',
    'composite_outer_owner',
    'composite_outer_render',
    'composite_types',
)
SEQUENCE=(
    '0190019001900127782259225922592259225922592259225922592259225922'
    '5922592259224594459443459445944594459443459445944594459445944594'
    '459443459443459445944594459445944594459445944345944346547778'
)
ORDERS=[NAMES[int(i)] for i in SEQUENCE]

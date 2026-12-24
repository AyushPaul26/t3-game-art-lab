"""A small synthetic skeleton for the tests: numbers only, no art."""


def skeleton():
    return {
        "skeleton": {"spine": "4.2.43"},
        "bones": [
            {"name": "root"},
            {"name": "arm", "parent": "root", "length": 100, "rotation": 30, "x": 10, "y": 20},
            {"name": "hand", "parent": "arm", "x": 100, "rotation": -15, "scaleX": 1.2, "shearY": 8},
            {"name": "tag", "parent": "hand", "x": 20, "y": 5, "inherit": "onlyTranslation"},
        ],
        "slots": [
            {"name": "glow", "bone": "root", "attachment": "glow", "color": "ffffff80"},
            {"name": "body", "bone": "arm", "attachment": "body"},
            {"name": "tag", "bone": "tag", "attachment": "tag"},
        ],
        "skins": [{"name": "default", "attachments": {
            "glow": {"glow": {"width": 200, "height": 200}},
            "tag": {"tag": {"x": 3, "y": -2, "rotation": 20, "scaleX": 1.5, "width": 30, "height": 10}},
            "body": {"body": {
                "type": "mesh", "width": 120, "height": 40, "hull": 6,
                "uvs": [0, 1, 0.5, 1, 1, 1, 1, 0, 0.5, 0, 0, 0],
                "triangles": [0, 1, 4, 0, 4, 5, 1, 2, 3, 1, 3, 4],
                # weighted: count, then bone, x, y, weight for each influence
                "vertices": [1, 1, 0, -20, 1, 2, 1, 60, -20, 0.5, 2, -40, -20, 0.5, 1, 2, 20, -20, 1,
                             1, 2, 20, 20, 1, 2, 1, 60, 20, 0.5, 2, -40, 20, 0.5, 1, 1, 0, 20, 1]}},
        }}],
        "animations": {"wave": {
            "slots": {"glow": {"rgba": [{"color": "ffffff80"}, {"time": 1, "color": "ff8040ff"}]}},
            "bones": {
                "arm": {"rotate": [{"curve": [0.2, 0, 0.3, 25]}, {"time": 0.5, "value": 25, "curve": [0.7, 25, 0.8, 0]}, {"time": 1}],
                        "translate": [{"curve": [0.2, 0, 0.3, 6, 0.1, 0, 0.4, -4]}, {"time": 0.5, "x": 6, "y": -4}, {"time": 1}]},
                "hand": {"scale": [{}, {"time": 0.5, "x": 1.1, "y": 0.9}, {"time": 1}], "shearx": [{}, {"time": 0.5, "value": 5}, {"time": 1}]},
            },
            "attachments": {"default": {"body": {"body": {"deform": [
                {}, {"time": 0.5, "offset": 2, "vertices": [3, -2, 3, -2], "curve": [0.6, 0, 0.8, 1]}, {"time": 1}]}}}},
            "drawOrder": [{"time": 0.3333, "offsets": [{"slot": "tag", "offset": -1}]}, {"time": 0.6667}],
        }},
    }


    PRESETS = {name: ADSRValues(**values) for name, values in json.load(f).items()}
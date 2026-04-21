        phase = carrier_phases
        if state.vibrato_on:
            phase -= (state.vibrato_depth / state.vibrato_freq) * np.cos(vibrato_phases)
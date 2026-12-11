import streamlit as st


def render_trace_controls(trace, state_key, render_step=None):
    """Render reusable controls for an immutable sequence of trace snapshots."""
    if not trace:
        st.info("There are no algorithm steps to display for this input.")
        return 0

    index_key = f"{state_key}_step"
    playing_key = f"{state_key}_playing"
    skip_first_tick_key = f"{state_key}_skip_first_tick"
    st.session_state.setdefault(index_key, 0)
    st.session_state.setdefault(playing_key, False)
    st.session_state.setdefault(skip_first_tick_key, False)
    st.session_state[index_key] = min(
        max(st.session_state[index_key], 0),
        len(trace) - 1,
    )

    @st.fragment(run_every=0.8 if st.session_state[playing_key] else None)
    def controls():
        finished_playback = False
        columns = st.columns(6)
        if columns[0].button("Start", key=f"{state_key}_start"):
            st.session_state[index_key] = 0
            st.session_state[playing_key] = False
            st.session_state[skip_first_tick_key] = False
            st.rerun()
        if columns[1].button(
            "Previous",
            key=f"{state_key}_previous",
            disabled=st.session_state[index_key] <= 0,
        ):
            st.session_state[index_key] -= 1
            st.session_state[playing_key] = False
            st.session_state[skip_first_tick_key] = False
            st.rerun()
        if columns[2].button(
            "Next",
            key=f"{state_key}_next",
            disabled=st.session_state[index_key] >= len(trace) - 1,
        ):
            st.session_state[index_key] += 1
            st.session_state[playing_key] = False
            st.session_state[skip_first_tick_key] = False
            st.rerun()
        if columns[3].button(
            "Pause" if st.session_state[playing_key] else "Play",
            key=f"{state_key}_play",
        ):
            st.session_state[playing_key] = not st.session_state[playing_key]
            st.session_state[skip_first_tick_key] = st.session_state[
                playing_key
            ]
            st.rerun()
        if columns[4].button("Restart", key=f"{state_key}_restart"):
            st.session_state[index_key] = 0
            st.session_state[playing_key] = False
            st.session_state[skip_first_tick_key] = False
            st.rerun()

        if st.session_state[playing_key]:
            if st.session_state[skip_first_tick_key]:
                st.session_state[skip_first_tick_key] = False
            elif st.session_state[index_key] < len(trace) - 1:
                st.session_state[index_key] += 1
                if st.session_state[index_key] == len(trace) - 1:
                    st.session_state[playing_key] = False
                    finished_playback = True
            else:
                st.session_state[playing_key] = False
                finished_playback = True

        current_index = st.session_state[index_key]
        columns[5].caption(f"{current_index + 1} / {len(trace)}")
        st.progress((current_index + 1) / len(trace))
        if render_step is not None:
            render_step(current_index)
        if finished_playback:
            st.rerun()

    controls()
    return st.session_state[index_key]

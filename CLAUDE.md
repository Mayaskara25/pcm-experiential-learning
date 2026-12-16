# PCM simulator project

Read `README.md` first. It holds the decisions, status, session plan and next step.
The research gaps and citations are in `docs/literature-review.md`. Its "VERIFIED" tags mean abstract-level checks only.
`design/mockup/Main.dc.html` is the reference for the UI. Its data is illustrative, so don't reuse its numbers.

- Python with NumPy, SciPy, Matplotlib or Plotly, and pytest. Keep solver code in `src/pcmsim/` and notebooks for exploration only.
- Every solver change must keep `tests/` passing, including the Stefan check and the energy-balance residual.
- Update the Status table in `README.md` when a session's goal is done.

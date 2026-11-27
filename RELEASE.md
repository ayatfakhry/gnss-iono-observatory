# Release checklist (Zenodo-ready, nothing published)
1. Decide the license (MIT is a proposal; edit LICENSE and .zenodo.json if you prefer another).
2. Make the GitHub repo (public), push, tag v1.4.1.
3. In Zenodo, link GitHub and enable the repo; creating the GitHub release mints the DOI using .zenodo.json and CITATION.cff.
4. Add the DOI to README and CITATION.cff.
Data are not bundled (raw RINEX and ionosphere maps are re-downloaded by the scripts from the open BKG mirror).

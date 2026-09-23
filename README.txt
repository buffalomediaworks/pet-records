TRACKING RECORDS OF ANIMALS — OPERATING INSTRUCTIONS
=====================================================

WHAT THIS IS
A small static-site generator for public pet medical-record pages. All the
facts live in plain YAML files under pets/<name>/. `build.py` renders them
into one self-contained HTML file per pet (images embedded) plus an index.
Nothing is hand-edited in HTML any more; the YAML is the source of truth
and git keeps the history of every change to the record.

    pet-records/
      build.py                   the generator
      site.yaml                  site title, disclaimer, font
      templates/                 record.html.j2 (the page), index.html.j2
      pets/izzy/                 ONE FOLDER PER PET
        profile.yaml             identity, clinic, pedigree, OFA, links
        watch_items.yaml         the "Current watch items" cards
        timeline.yaml            one line per milestone
        visits.yaml              clinical history, one entry per visit/episode
        labs.yaml                analyte catalog + every blood draw
        vaccines.yaml            current status table + administration log
        weights.yaml             every weigh-in
        imaging.yaml             radiology studies (with or without films)
        sources.yaml             the documents everything is cited to
        images/portrait.jpg      banner photo
        images/<study>/*.jpg     full-res radiographs (thumbnailed at build)
      source-records/izzy/       original clinic PDFs, dated names — NOT in git
      scripts/find_duplicates.py dedupe a new batch before ingesting it
      docs/                      BUILD OUTPUT (generated, not in git)
      .github/workflows/         builds + deploys to GitHub Pages on push
      requirements.txt           pyyaml, jinja2, pillow
      Dockerfile, Caddyfile,     Railway / container hosting (see below)
      railway.json, .dockerignore

FIRST-TIME SETUP (local)
  pip install -r requirements.txt
  python build.py --check        validates the YAML, writes nothing
  python build.py                writes docs/index.html and docs/izzy/index.html
  Open docs/izzy/index.html in a browser.

FIRST-TIME SETUP (GitHub Pages — do once)
  1. Create a GitHub repo (public), e.g. pet-records. Push this folder to
     branch `main` (the .gitignore keeps source-records/ and docs/ out).
  2. Repo Settings -> Pages -> Build and deployment -> Source: "GitHub Actions".
  3. Push (or Actions -> "Build and deploy record pages" -> Run workflow).
     The site appears at https://<your-username>.github.io/<repo>/ with Izzy
     at .../izzy/. Every later push rebuilds and redeploys automatically.
  If you would rather not use Actions, run `python build.py` locally and
  host docs/ anywhere (Netlify Drop, Synology Web Station, S3).

FIRST-TIME SETUP (Railway — alternative or addition to Pages)
  The repo ships a Dockerfile (build stage runs build.py, serve stage is
  Caddy with gzip), a Caddyfile, and railway.json. Railway reads them
  automatically.
  1. railway.com -> New Project -> Deploy from GitHub repo -> pick this repo.
     (Or from a terminal: `railway init` then `railway up` in this folder.)
  2. Wait for the first deploy (about a minute). Settings -> Networking ->
     Generate Domain gives a *.up.railway.app URL; add a custom domain there
     if you want one. Izzy is at <domain>/izzy/, the pet list at /.
  3. Every push to main redeploys. No environment variables are needed;
     Railway injects PORT and the Caddyfile listens on it.
  What the container serves: only docs/ — source-records/ and .git never
  enter the image (.dockerignore). Pages are sent with noindex and a
  one-hour cache; gzip cuts the 1.4 MB record page to about 1.1 MB.
  Local test if Docker is installed:
    docker build -t pet-records . && docker run --rm -p 8080:8080 pet-records
    then open http://localhost:8080/izzy/
  Cost: Railway's free tier is a trial; after that the smallest plan applies.
  GitHub Pages stays free, so keep it unless you want Railway's domain/tooling.

ADDING A NEW BATCH OF RECORDS — THE ROUTINE
  1. Dedupe first:
       python scripts/find_duplicates.py "<folder with the new PDFs>" --against source-records/izzy
     It prints duplicate sets within the batch and anything already on file.
  2. Copy each genuinely new document into source-records/izzy/ with a dated
     name: YYYY-MM-DD_clinic-what-it-is.pdf. Add a line for it in
     pets/izzy/sources.yaml (id, file, received, cite — `cite: null` keeps
     it out of the footer).
  3. Enter the medical content:
       a visit      -> visits.yaml (+ timeline.yaml if it is a milestone)
       a blood draw -> labs.yaml: append to `draws`, then move
                       display.current / display.priors along. Values are
                       "16 H" style strings — the lab's own flag, never
                       computed. Unknown analyte keys fail the build.
       vaccines     -> vaccines.yaml `current` (and `history`), update `as_of`
       weights      -> weights.yaml
       imaging      -> imaging.yaml; put full-res JPEGs in images/<study-id>/
       watch items  -> watch_items.yaml whenever the clinical picture changes
  4. python build.py --check, then python build.py, look at the page.
  5. git add -A && git commit -m "Izzy: <what arrived>" && git push
     GitHub Actions rebuilds and publishes. Done.

WHAT STAYS OFF THE PAGE (public record — these rules are deliberate)
  - Owner name beyond the pet's surname, home address, phone numbers, email
    addresses, account and invoice numbers, charge amounts, payment method,
    insurance claim numbers, staff remarks about billing.
  - Microchip and rabies tag numbers (kept in the source PDFs only).
  - Anything about other animals or people mentioned in the chart.
  - Interpretation beyond what the source documents say. Lab and radiology
    language is quoted/attributed ("lab note", "Dr. Rendano"). The footer
    disclaimer stays.
  Surname, clinic, patient ID and the pedigree links are approved for public.

ADDING ANOTHER PET
  Copy pets/izzy/ to pets/<newname>/, replace the contents of each YAML,
  drop in a portrait, run build.py. The index page lists every pet folder.
  Breed-specific bits (Berner-Garde block, "whelped") are in the template;
  edit templates/record.html.j2 if a pet needs different banner fields.

CONVENTIONS
  - Dates are ISO (2026-06-23). Ranges are strings: "2025-09-04 – 2025-09-06".
  - YAML gotcha: quote bare N, Y, Yes, No, On, Off values ("N") or YAML reads
    them as booleans. The build catches the common case.
  - Radiograph thumbnails: grayscale, <=1000 px, JPEG q55, base64. Portrait
    <=520 px q80. Constants at the top of build.py.
  - The page's only external dependency is Google Fonts (Archivo).

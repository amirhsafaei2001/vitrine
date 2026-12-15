---
name: vitrine
description: Build or update a person's online resume / portfolio website with Vitrine — add, edit or remove achievements, projects, jobs, skills and certificates, set the profile, and build the static site for GitHub Pages. Use when someone asks to add something to their resume, portfolio or Vitrine site, or to turn their CV into a Vitrine portfolio.
---

# Vitrine

Vitrine turns one JSON file into a static portfolio site. The person's data lives in
`my-data/achievements.json` (never committed); `data/sample.json` is only the demo.

## Choose a way in

1. **MCP tools available** (`get_portfolio`, `set_profile`, `add_achievement`, `update_achievement`,
   `remove_achievement`, `build_site`): use them. They validate every change.
2. **No MCP, but file access**: edit `my-data/achievements.json` directly, then run `python make.py`
   from the project root. If the file does not exist yet, create it with at least a profile name.

## Workflow

1. Read what exists first (`get_portfolio`, or open the JSON file).
2. Turn what the person told you into records. Use only facts they gave you; ask when a date,
   level or link is unclear instead of guessing.
3. Save, then build (`build_site` or `python make.py`) and read any error: it names the record and field.
4. Tell the person what changed and how to preview: `python -m http.server 8000 --directory dist`.
5. Publishing is theirs: they open the panel (`start.bat`, or `python panel/server.py`) and click
   **Publish to GitHub**, which shows a preview and asks for confirmation. Never publish or push for them.

## Data format

```json
{
  "profile": {
    "name": "required",
    "title": "job title", "tagline": "one sentence", "about": "short bio", "location": "city",
    "lang": "fa | en",
    "links": [{ "title": "LinkedIn", "url": "https://..." }]
  },
  "achievements": [
    {
      "title": "required",
      "date": "YYYY | YYYY-MM | YYYY-MM-DD",
      "description": "what was done and the result",
      "category": "free text: Project, Experience, Skill, Certificate…",
      "tags": ["skills", "and", "tools"],
      "level": "Intern | Junior | Mid-level | Senior",
      "featured": true,
      "links": [{ "title": "Demo", "url": "https://..." }]
    }
  ]
}
```

Rules the build enforces: unknown fields are rejected; links must be `https://`, `http://` or `mailto:`;
anything that looks like an API key, token or password stops the build.

## Writing good entries

- Title: what it was, in a few words ("Redesigned the checkout flow").
- Description: one or two sentences with a concrete result ("cut checkout time by 30%").
- Mark two or three of the strongest items as `featured`.
- Keep the site language (`lang`) consistent with the text you write.
- Everything in the file becomes public: no phone numbers, home addresses, salaries or secrets.

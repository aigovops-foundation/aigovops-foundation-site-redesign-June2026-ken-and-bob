"""Build learning/university-ai-courses/index.html (run: python3 scripts/build_university_programs.py).

Same content and look as the canvas artboard (project/Main.dc.html), written as plain static HTML in the
site's Wren Café layer. Every program is in the markup; the program switch only hides sections, so the page
is complete without script.
"""
import html, sys, pathlib

REPO = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1]
OUT = REPO / "learning/university-ai-courses/index.html"
SRC = (REPO / "learning/resources/index.html").read_text(encoding="utf-8")

def cut(start, end_marker, inclusive_end=False):
    a = SRC.index(start)
    b = SRC.index(end_marker, a)
    return SRC[a:b + (len(end_marker) if inclusive_end else 0)]

csp = cut('<meta http-equiv="Content-Security-Policy"', "\n")
css_links = cut('<link rel="stylesheet" href="/css/style.css', "<script defer data-domain")
header = cut('<a href="#main-content" class="skip-link">', '<main id="main-content"')
footer = cut('<footer class="site-footer site-footer--line">', "<script>")

E = html.escape
U = "https://www.aigovops-foundation.com/learning/university-ai-courses/"
PRACTICE = "https://practice.aigovops-foundation.com/levels/"

C = {
 "cs50x": ("Harvard University", "#5", "CS50x: CS50’s Introduction to Computer Science", "https://cs50.harvard.edu/x/", "English", "the whole course as OpenCourseWare: lectures, problem sets and a final project; a certificate costs extra on edX", "Self-paced; no programming experience needed", False),
 "mit6006": ("MIT", "#1", "6.006 Introduction to Algorithms", "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/", "English", "lecture videos, notes, and problem sets and exams with solutions", "Spring 2020", False),
 "mit1801": ("MIT", "#1", "18.01SC Single Variable Calculus", "https://ocw.mit.edu/courses/18-01sc-single-variable-calculus-fall-2010/", "English", "lecture and recitation videos, notes, and problem sets and exams with solutions, built for independent study", "OCW Scholar, Fall 2010; assumes high school algebra and trigonometry", False),
 "mit1806": ("MIT", "#1", "18.06SC Linear Algebra (Gilbert Strang)", "https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/", "English", "every lecture on video, summary notes and problem-solving videos", "OCW Scholar, Fall 2011", False),
 "stat110": ("Harvard University", "#5", "Stat 110 Probability (Joe Blitzstein)", "https://stat110.hsites.harvard.edu/", "English", "lecture videos on YouTube, a free online edition of the textbook, and a free edX course", "Needs single-variable calculus and some matrices", False),
 "cs50ai": ("Harvard University", "#5", "CS50’s Introduction to Artificial Intelligence with Python", "https://pll.harvard.edu/course/cs50s-introduction-artificial-intelligence-python", "English", "audit it on edX at no cost; a certificate costs extra", "Self-paced, about 7 weeks at 10–30 hours a week", False),
 "cs188": ("UC Berkeley", "=20", "CS 188 Introduction to Artificial Intelligence", "https://ai.berkeley.edu/", "English", "slides, lecture videos, the Pac-Man projects and past exams, open for self-study", "Videos from 2012–2014; projects still used today", False),
 "mit6034": ("MIT", "#1", "6.034 Artificial Intelligence (OpenCourseWare)", "https://ocw.mit.edu/courses/6-034-artificial-intelligence-fall-2010/", "English", "video lectures and course materials under a Creative Commons license (CC BY-NC-SA)", "Fall 2010 recording, a classic", True),
 "mit6s191": ("MIT", "#1", "6.S191 Introduction to Deep Learning", "https://introtodeeplearning.com/", "English", "lecture videos, slides and software labs", "2026 edition", False),
 "ntu": ("National Taiwan University", "#54", "Introduction to Generative AI and Machine Learning (Hung-yi Lee)", "https://speech.ee.ntu.edu.tw/~hylee/GenAI-ML/2025-fall.php", "Mandarin", "lectures on YouTube and the course page", "Fall 2025", True),
 "cs229": ("Stanford University", "=2", "CS229 Machine Learning", "https://cs229.stanford.edu/", "English", "the full 2018 lecture series on YouTube and the lecture notes; some current class files need a Stanford login", "Autumn 2018 lectures", False),
 "cmu11785": ("Carnegie Mellon University", "#55", "11-785 Introduction to Deep Learning", "https://deeplearning.cs.cmu.edu/", "English", "lecture videos on YouTube and the course site", "Every semester", False),
 "nyu": ("New York University", "#58", "DS-GA 1008 Deep Learning (Yann LeCun, Alfredo Canziani)", "https://atcold.github.io/NYU-DLSP21/", "English", "captioned lecture videos, slides, PyTorch notebooks and written notes", "Spring 2021", False),
 "i2dl": ("Technical University of Munich", "#25", "I2DL Introduction to Deep Learning", "https://niessner.github.io/I2DL/", "English", "lectures and exercises, open to learners outside TUM", "Current semester", False),
 "csc413": ("University of Toronto", "#32", "CSC413/2516 Neural Networks and Deep Learning", "https://uoft-csc413.github.io/2023", "English", "slides, Roger Grosse’s course notes and notebooks", "Winter 2023 site", False),
 "uva": ("University of Amsterdam", "#60", "Deep Learning 1 and 2 tutorials (MSc AI)", "https://uvadlc-notebooks.readthedocs.io/", "English", "Jupyter notebook tutorials", "Pairs with any of the four", True),
 "cs224n": ("Stanford University", "=2", "CS224N Natural Language Processing with Deep Learning", "https://web.stanford.edu/class/cs224n/", "English", "lecture videos (latest Spring 2024), slides and assignments", "Spring 2024 lectures", False),
 "cmu11711": ("Carnegie Mellon University", "#55", "11-711 Advanced Natural Language Processing", "https://cmu-l3.github.io/anlp-spring2025", "English", "Fall 2024 lectures on YouTube; course site and assignments", "Spring 2025 site", False),
 "tokyo": ("The University of Tokyo", "#39", "Large Language Model course (Matsuo-Iwasawa Lab)", "https://weblab.t.u-tokyo.ac.jp/en/news/20240926", "Japanese", "the LLM course content, released free of charge; most of the lab’s courses are free, a few are paid", "Released September 2024", True),
 "uclrl": ("UCL", "=8", "Reinforcement Learning (David Silver)", "https://www.davidsilver.uk/teaching/", "English", "ten lecture videos and slides", "2015, still a standard start", False),
 "cs336": ("Stanford University", "=2", "CS336 Language Modeling from Scratch", "https://stanford-cs336.github.io/spring2025/", "English", "lectures on YouTube; assignments on GitHub", "Spring 2025", False),
 "cs285": ("UC Berkeley", "=20", "CS 185/285 Deep Reinforcement Learning", "https://rail.eecs.berkeley.edu/deeprlcourse/", "English", "the Fall 2023 lecture recordings on YouTube and the course site", "Fall 2023 recordings", False),
 "mit65940": ("MIT", "#1", "6.5940 TinyML and Efficient AI Computing (Song Han)", "https://hanlab.mit.edu/courses/2026-fall-65940", "English", "slides and lecture videos", "Fall 2026", False),
 "cs25": ("Stanford University", "=2", "CS25 Transformers United (seminar)", "https://web.stanford.edu/class/cs25/", "English", "anyone can audit the livestream, no sign-up; recordings go up on YouTube", "V6, Spring 2026", False),
 "llmagents": ("UC Berkeley", "=20", "Advanced Large Language Model Agents (Dawn Song)", "https://rdi.berkeley.edu/adv-llm-agents/sp25", "English", "lecture recordings, slides and the reading list for each lecture", "Spring 2025 open course", False),
 "cs2881r": ("Harvard University", "#5", "CS 2881R AI Safety (Boaz Barak)", "https://boazbk.github.io/mltheoryseminar/", "English", "lecture recordings on YouTube and the course site", "Fall 2025", False),
}

PROGRAMS = [
 dict(id="bachelors", name="Bachelor’s", tag="Program 1 · Bachelor’s level", h2="A Free Bachelor’s-Level Program in AI",
      who="For anyone starting out. It assumes high school algebra and trigonometry, and no programming. Four stages: programming, the math, AI, then deep learning, with a capstone at the end.",
      stages=[("Programming and computer science", "Take both, in order", [(None, ["cs50x", "mit6006"])]),
              ("The math under machine learning", "Take all three, in order", [(None, ["mit1801", "mit1806", "stat110"])]),
              ("Artificial intelligence", "Take CS50 AI and CS 188", [(None, ["cs50ai", "cs188", "mit6034"])]),
              ("Deep learning", "Take 6.S191", [(None, ["mit6s191", "ntu"])])],
      cap=("Build something, then govern it.", "Your CS50x final project is the build. Then run it through the Foundation’s Practice Level 100 worksheet: one hour on a real case, a rule in your own words and a signed receipt.",
           [("Practice Level 100 · Begin", PRACTICE + "100-begin/WORKSHEET.html")])),
 dict(id="masters", name="Master’s", tag="Program 2 · Master’s level", h2="A Free Master’s-Level Program in AI",
      who="For anyone who has finished the Bachelor’s-level program, or has the same programming, calculus, linear algebra and probability. A shared core first, then one track in depth.",
      stages=[("Core: machine learning", "Take CS229", [(None, ["cs229"])]),
              ("Core: deep learning", "Choose one of the four", [(None, ["cmu11785", "nyu", "i2dl", "csc413", "uva"])]),
              ("Specialize", "Pick one track", [("Track A · Language and large language models (take CS224N, then 11-711)", ["cs224n", "cmu11711", "tokyo"]),
                                                ("Track B · Reinforcement learning (then Berkeley CS 285 at PhD level)", ["uclrl"])])],
      cap=("Ship a governed system.", "Build a project in your track, then take it through the Foundation’s Practice Levels 200 to 400: retrofit a rule onto it, hold it, and prove it.",
           [("Practice Level 200 · Retrofit", PRACTICE + "200-retrofit/WORKSHEET.html"), ("Practice Level 400 · Prove it", PRACTICE + "400-prove/WORKSHEET.html")])),
 dict(id="phd", name="PhD", tag="Program 3 · PhD level", h2="A Free PhD-Level Program in AI",
      who="For anyone who has finished the Master’s-level program. A PhD is research under an advisor, and no page can give you that. This program takes you to the research frontier: depth first, then the seminars where the field is argued.",
      stages=[("Qualifying depth", "Choose two", [(None, ["cs336", "cs285", "mit65940"])]),
              ("Research seminars", "Follow all three", [(None, ["cs25", "llmagents", "cs2881r"])])],
      cap=("Ask one question and answer it in public.", "Pick one open question from the seminars. Reproduce one paper on it, write up what held and what didn’t, and publish it. Then put your result through Practice Level 400: prove it.",
           [("Practice Level 400 · Prove it", PRACTICE + "400-prove/WORKSHEET.html")])),
]

CHECK = '<svg class="uc-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/></svg>'
ARROW = '<svg class="uc-arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7"/><path d="M9 7h8v8"/></svg>'

def card(cid):
    uni, rank, title, url, lang, free, when, optional = C[cid]
    chips = ""
    if optional or lang != "English":
        chips = '<p class="uc-chips">' + ('<span class="uc-chip uc-chip-opt">Optional</span>' if optional else "") + \
                (f'<span class="uc-chip">Taught in {E(lang)}</span>' if lang != "English" else "") + "</p>"
    label = f"Open {title}, {uni} (opens in a new tab)"
    return f'''            <article class="uc-card">
              <div class="uc-top"><p class="uc-uni">{E(uni)}</p><p class="uc-rank">QS {E(rank)}</p></div>
              <h4>{E(title)}</h4>
              {chips}
              <p class="uc-free">{CHECK}<span><b>Free:</b> {E(free)}</span></p>
              <p class="uc-when">{E(when)}</p>
              <a class="uc-go" href="{E(url)}" target="_blank" rel="noopener" aria-label="{E(label)}" data-ev="University courses: {E(cid)}">Open the course {ARROW}</a>
            </article>'''

def program(p, i):
    stage_map = "".join(f'<li><span>{n}</span>{E(t)}</li>' for n, (t, _, _) in enumerate(p["stages"], 1)) + '<li><span>✓</span>Capstone</li>'
    stages = []
    for n, (title, rule, groups) in enumerate(p["stages"], 1):
        g_html = []
        for label, ids in groups:
            lab = f'<p class="uc-track">{E(label)}</p>' if label else ""
            g_html.append(f'''          <div class="uc-group">{lab}
          <div class="uc-grid">
{chr(10).join(card(c) for c in ids)}
          </div></div>''')
        stages.append(f'''        <div class="uc-stage">
          <div class="uc-stage-head"><h3><span>Stage {n}</span>{E(title)}</h3><p class="uc-rule">{E(rule)}</p></div>
{chr(10).join(g_html)}
        </div>''')
    ct, cb, links = p["cap"]
    cap_links = "".join(f'<a class="uc-btn" href="{E(u)}" target="_blank" rel="noopener" data-ev="University courses: {E(l)}">{E(l)}</a>' for l, u in links)
    return f'''      <section class="uc-program" id="{p["id"]}" aria-labelledby="h-{p["id"]}" data-program="{p["id"]}">
        <div class="uc-program-head">
          <p class="uc-tag">{E(p["tag"])}</p>
          <h2 id="h-{p["id"]}">{E(p["h2"])}</h2>
          <p class="uc-who">{E(p["who"])}</p>
          <ol class="uc-map" aria-label="Program structure">{stage_map}</ol>
        </div>
{chr(10).join(stages)}
        <div class="uc-cap">
          <div class="uc-cap-text"><p class="uc-tag uc-tag-green">Capstone</p><h3>{E(ct)}</h3><p>{E(cb)}</p></div>
          <div class="uc-cap-links">{cap_links}</div>
        </div>
      </section>'''

n_courses = sum(len(ids) for p in PROGRAMS for _, _, gs in p["stages"] for _, ids in gs)
n_unis = len({C[c][0] for p in PROGRAMS for _, _, gs in p["stages"] for _, ids in gs for c in ids})
counts = {p["id"]: sum(len(ids) for _, _, gs in p["stages"] for _, ids in gs) for p in PROGRAMS}
assert n_courses == len(C) == 26 and n_unis == 12, (n_courses, n_unis)

STYLE = """
/* ── Free AI programs — three self-study programs (Bachelor's, Master's, PhD level) built from free courses
   by QS top-100 universities, in the Wren Café layer. Designed on the Claude Design canvas "Free AI courses from
   top universities — page redesign". Layout: hero with the program ladder, a program switch (script only),
   three programs of stages and course cards, each ending in a capstone, how we built them, one next step.
   Every class carries uc-. ── */
.uc{display:block;background:var(--wc-cream);color:var(--wc-charcoal);font-family:var(--wc-sans);font-size:17px;line-height:1.6;padding-bottom:56px}
.uc :where(*,*::before,*::after){box-sizing:border-box}
.uc :where(p,h1,h2,h3,h4,ol,li,dl,dt,dd){margin:0;padding:0}
.uc :where(a){color:var(--wc-green-ink);text-underline-offset:3px}
.uc :focus-visible{outline:var(--wc-focus);outline-offset:var(--wc-focus-offset)}
.uc-wrap{max-width:1180px;margin:0 auto;padding-left:max(24px,env(safe-area-inset-left,0px));padding-right:max(24px,env(safe-area-inset-right,0px))}
.uc-mono{font-family:var(--wc-mono);font-weight:600;font-size:.75rem;letter-spacing:.14em;text-transform:uppercase}
.uc-hero{display:flex;flex-wrap:wrap;gap:40px 56px;align-items:center;padding-block:56px 44px}
.uc-hero-text{flex:999 1 540px;min-width:0;display:flex;flex-direction:column;gap:18px}
.uc-eyebrow{color:var(--wc-green-ink)}
.uc-eyebrow a{color:inherit}
.uc-h1{font-family:var(--wc-serif);font-weight:560;font-size:clamp(2.4rem,5.2vw,4.1rem);line-height:1.06;letter-spacing:-.015em;text-wrap:balance}
.uc-lede{max-width:58ch;color:var(--wc-ink-soft);font-size:1.16rem;text-wrap:pretty}
.uc-plain{max-width:58ch;font-weight:600}
.uc-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(120px,100%),1fr));gap:12px;max-width:600px;margin-top:6px}
.uc-stats div{border-top:2px solid var(--wc-charcoal);padding-top:10px}
.uc-stats dt{color:var(--wc-ink-soft);letter-spacing:.12em}
.uc-stats dd{font-family:var(--wc-serif);font-weight:600;font-size:2.1rem;line-height:1.1;margin-top:2px}
.uc-ladder{flex:1 1 360px;min-width:0;background:var(--wc-deep-cream);border-radius:var(--wc-r-door);padding:28px 24px 24px;display:flex;flex-direction:column;gap:14px}
.uc-ladder-line{font-family:var(--wc-serif);font-style:italic;font-weight:500;font-size:1.15rem;color:var(--wc-coffee)}
.uc-rungs{position:relative;padding:4px 22px;display:flex;flex-direction:column;gap:14px}
.uc-rungs::before,.uc-rungs::after{content:"";position:absolute;top:-6px;bottom:-6px;width:5px;border-radius:3px;background:var(--wc-charcoal)}
.uc-rungs::before{left:8px}.uc-rungs::after{right:8px}
.uc-rung{position:relative;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 18px;background:#FFFFFF;border:1px solid var(--wc-card-line);border-radius:var(--wc-r-card);color:var(--wc-charcoal)!important;text-decoration:none!important;transition:transform .18s,box-shadow .18s}
.uc-rung:hover{transform:translateX(4px);box-shadow:var(--wc-shadow-sm)}
.uc-rung-first{border:1.5px solid var(--wc-green)}
.uc-rung-name{display:flex;flex-direction:column;gap:2px;min-width:0}
.uc-rung-name .uc-mono{color:var(--wc-green-ink);letter-spacing:.12em}
.uc-rung-name b{font-family:var(--wc-serif);font-weight:600;font-size:1.2rem;line-height:1.2}
.uc-rung-count{display:flex;flex-direction:column;align-items:flex-end;gap:6px;white-space:nowrap;font-weight:600;font-size:15px;color:var(--wc-ink-soft)}
.uc-first{color:#FFFFFF;background:var(--wc-orange-ink);border-radius:999px;padding:3px 9px;letter-spacing:.1em}
.uc-switch{border-block:1px solid var(--wc-line);background:#FFFFFF}
.uc-switch .uc-wrap{padding-block:18px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 20px}
.uc-pills{display:flex;flex-wrap:wrap;gap:8px}
.uc-pill{min-height:44px;padding:8px 18px;border-radius:999px;border:1.5px solid rgba(43,43,40,.22);background:#FFFFFF;color:var(--wc-charcoal);font:600 15.5px/1.2 var(--wc-sans);cursor:pointer}
.uc-pill[aria-pressed="true"]{background:var(--wc-green);border-color:var(--wc-green);color:#FFFFFF}
.uc-showing{font-size:15px;color:var(--wc-ink-soft)}
.uc-program{padding-top:64px;scroll-margin-top:80px}
.uc-program-head{display:flex;flex-direction:column;gap:14px;padding-bottom:26px;border-bottom:2px solid var(--wc-charcoal)}
.uc-tag{font-family:var(--wc-mono);font-weight:600;font-size:.75rem;letter-spacing:.14em;text-transform:uppercase;color:var(--wc-orange-ink)}
.uc-tag-green{color:var(--wc-green-ink)}
.uc-program-head h2{font-family:var(--wc-serif);font-weight:700;font-size:clamp(1.8rem,3.4vw,2.7rem);line-height:1.12;letter-spacing:-.01em;text-wrap:balance}
.uc-who{max-width:70ch;color:var(--wc-ink-soft);font-size:1.08rem}
.uc-map{list-style:none;display:flex;flex-wrap:wrap;gap:8px;margin-top:6px!important}
.uc-map li{display:flex;align-items:center;gap:8px;background:#FFFFFF;border:1px solid var(--wc-line);border-radius:999px;padding:5px 14px 5px 6px;font-weight:600;font-size:14.5px}
.uc-map li span{display:inline-flex;align-items:center;justify-content:center;min-width:26px;height:26px;padding:0 6px;border-radius:999px;background:var(--wc-green);color:#FFFFFF;font-family:var(--wc-mono);font-size:.75rem}
.uc-stage{padding-top:34px;display:flex;flex-direction:column;gap:16px}
.uc-stage-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 16px}
.uc-stage-head h3{display:flex;align-items:baseline;gap:12px;font-family:var(--wc-serif);font-weight:600;font-size:1.45rem;line-height:1.2}
.uc-stage-head h3 span{font-family:var(--wc-mono);font-size:.8rem;font-weight:600;color:var(--wc-green-ink);letter-spacing:.08em;text-transform:uppercase}
.uc-rule{font-family:var(--wc-mono);font-weight:600;font-size:.75rem;letter-spacing:.1em;text-transform:uppercase;color:var(--wc-orange-ink)}
.uc-group{display:flex;flex-direction:column;gap:10px}
.uc-track{font-weight:700;font-size:15.5px;margin-top:4px!important}
.uc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));gap:16px}
.uc-card{background:#FFFFFF;border:1px solid var(--wc-card-line);border-radius:var(--wc-r-card);box-shadow:var(--wc-shadow-sm);padding:20px 20px 18px;display:flex;flex-direction:column;gap:10px;min-width:0;transition:transform .18s,box-shadow .18s}
.uc-card:hover{transform:translateY(-4px);box-shadow:var(--wc-shadow)}
.uc-top{display:flex;align-items:center;justify-content:space-between;gap:10px}
.uc-uni{font-family:var(--wc-mono);font-weight:600;font-size:.75rem;letter-spacing:.1em;text-transform:uppercase;color:var(--wc-ink-soft);min-width:0}
.uc-rank{flex-shrink:0;font-family:var(--wc-mono);font-weight:600;font-size:.75rem;letter-spacing:.06em;color:var(--wc-green-ink);background:var(--wc-deep-cream);border-radius:999px;padding:3px 10px}
.uc-card h4{font-family:var(--wc-serif);font-weight:600;font-size:1.22rem;line-height:1.22;text-wrap:balance;overflow-wrap:anywhere}
.uc-chips{display:flex;flex-wrap:wrap;gap:6px}
.uc-chip{font-size:13.5px;font-weight:600;color:var(--wc-ink-soft);border:1px solid rgba(43,43,40,.25);border-radius:999px;padding:2px 10px}
.uc-chip-opt{color:var(--wc-orange-ink);border-color:rgba(156,78,18,.45)}
.uc-free{display:flex;gap:10px;align-items:flex-start;border-top:1px solid rgba(43,43,40,.1);padding-top:10px!important;font-size:15.5px;line-height:1.5;color:var(--wc-ink-soft)}
.uc-free b{color:var(--wc-charcoal)}
.uc-ico{width:20px;height:20px;flex-shrink:0;margin-top:3px;fill:none;stroke:var(--wc-green-ink);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.uc-when{font-size:14.5px;color:var(--wc-ink-soft)}
.uc-go{margin-top:auto;align-self:flex-start;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:999px;border:1.5px solid var(--wc-green);color:var(--wc-green-ink)!important;font-weight:600;font-size:15px;text-decoration:none!important;transition:background .15s,color .15s}
.uc-go:hover{background:var(--wc-green-deep);border-color:var(--wc-green-deep);color:#FFFFFF!important}
.uc-arrow{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.uc-cap{margin-top:34px;background:var(--wc-deep-cream);border-radius:var(--wc-r-door);padding:28px 30px;display:flex;flex-wrap:wrap;gap:18px 36px;align-items:center;justify-content:space-between}
.uc-cap-text{flex:999 1 460px;min-width:0;display:flex;flex-direction:column;gap:8px}
.uc-cap-text h3{font-family:var(--wc-serif);font-style:italic;font-weight:500;font-size:1.6rem;line-height:1.2}
.uc-cap-text p:last-child{color:var(--wc-ink-soft);max-width:66ch}
.uc-cap-links{flex:1 1 240px;display:flex;flex-direction:column;gap:10px;align-items:flex-start}
.uc-btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:999px;border:1.5px solid var(--wc-green);background:var(--wc-green);color:#FFFFFF!important;font-weight:600;font-size:15.5px;line-height:1.2;text-decoration:none!important;transition:background .15s,border-color .15s}
.uc-btn:hover{background:var(--wc-green-deep);border-color:var(--wc-green-deep)}
.uc-how{margin-top:80px;background:var(--wc-deep-cream)}
.uc-how .uc-wrap{padding-block:48px;display:flex;flex-direction:column;gap:22px}
.uc-how h2,.uc-next h2{font-family:var(--wc-serif);font-weight:700;font-size:clamp(1.4rem,2.5vw,2rem);line-height:1.2}
.uc-how-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:22px 28px}
.uc-how-grid div{display:flex;flex-direction:column;gap:8px}
.uc-how-grid svg{width:26px;height:26px;fill:none;stroke:var(--wc-green-ink);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.uc-how-grid b{font-weight:700}
.uc-how-grid p{color:var(--wc-ink-soft);font-size:16px}
.uc-next{padding-block:56px 16px}
.uc-next-box{background:#FFFFFF;border:1px solid var(--wc-card-line);border-radius:var(--wc-r-door);box-shadow:var(--wc-shadow);padding:36px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:20px 32px}
.uc-next-text{flex:999 1 420px;min-width:0;display:flex;flex-direction:column;gap:8px}
.uc-next h2{font-style:italic;font-weight:500;font-size:clamp(1.5rem,2.8vw,2.1rem)}
.uc-next-text p:last-child{color:var(--wc-ink-soft);max-width:52ch}
.uc-btn-big{min-height:48px;padding:0 24px;font-size:16.5px}
.uc-fine{padding-block:24px 0;display:flex;flex-direction:column;gap:10px;color:var(--wc-ink-soft);font-size:14.5px}
.uc-fine p{max-width:90ch}
.uc-aitag{align-self:flex-start;font-family:var(--wc-mono);font-size:.75rem;font-weight:600;letter-spacing:.06em;padding:4px 9px;border:1.5px solid var(--wc-ink-soft);border-radius:6px}
@media (prefers-reduced-motion: reduce){.uc *{transition:none!important}.uc-card:hover,.uc-rung:hover{transform:none}}
"""

def stat(label, n):
    return f'<div><dt class="uc-mono">{label}</dt><dd>{n}</dd></div>'

HOW = [
 ('<path d="M2 9l10-4 10 4-10 4z"/><path d="M6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5"/><path d="M22 9v6"/>', "Only top-100 universities", "Every course comes from a university in the QS World University Rankings 2027, published 18 June 2026. Ranks shown are QS 2027; \"=\" means a tie."),
 ('<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/>', "Free without enrolling", "A few ask for a free account, and some current class files are for enrolled students only. Each card says exactly what’s free."),
 ('<path d="M4 5h6a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H4z"/><path d="M20 5h-6a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h7z"/>', "Our sequence, their courses", "The order, the levels and the capstones are the Foundation’s suggestion. No university designed or endorses these programs, and none of them gives credit or a certificate through us."),
 ('<rect x="4" y="5" width="16" height="16" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>', "Checked 15 November 2026", "Every link goes to the university’s own course page, checked on 15 November 2026. Offerings change; if one has moved, please tell us."),
]
how_html = "".join(f'<div><svg viewBox="0 0 24 24" aria-hidden="true">{svg}</svg><b>{E(t)}</b><p>{E(d)}</p></div>' for svg, t, d in HOW)

SCRIPT = """
(function(){
  var t = document.querySelector('.nav-toggle'), n = document.querySelector('.main-nav');
  if (t && n) t.addEventListener('click', function(){ var o = n.classList.toggle('open'); t.setAttribute('aria-expanded', o); });
  document.addEventListener('click', function(e){
    var a = e.target.closest && e.target.closest('[data-ev]');
    if (a && window.plausible) { try { window.plausible(a.getAttribute('data-ev')); } catch (_) {} }
  });
  // The program switch is an enhancement: every program is in the markup, so the page is whole without script.
  var bar = document.getElementById('uc-switch'), out = document.getElementById('uc-showing');
  var programs = [].slice.call(document.querySelectorAll('.uc-program'));
  if (!bar || !out || !programs.length) return;
  var pills = [].slice.call(bar.querySelectorAll('.uc-pill'));
  var total = document.querySelectorAll('.uc-card').length;
  function show(id){
    var n = 0;
    programs.forEach(function(p){
      var on = id === 'all' || p.getAttribute('data-program') === id;
      p.hidden = !on;
      if (on) n += p.querySelectorAll('.uc-card').length;
    });
    pills.forEach(function(b){ b.setAttribute('aria-pressed', String(b.getAttribute('data-show') === id)); });
    out.textContent = id === 'all' ? 'Showing all three programs · ' + total + ' courses' : 'Showing ' + n + ' of ' + total + ' courses';
  }
  pills.forEach(function(b){ b.addEventListener('click', function(){ show(b.getAttribute('data-show')); }); });
  bar.hidden = false;
  show('all');
})();
"""

# Page-level structured data (2026-12-07), built as data so nothing in it can break the <script> block.
import json as _json
_ld = {
    "@context": "https://schema.org", "@type": "CollectionPage", "@id": U, "url": U,
    "name": "Free AI Programs at Bachelor's, Master's and PhD Level | AiGovOps Foundation Academy",
    "description": (f"Three free self-study programs in AI, at Bachelor's, Master's and PhD level, built from {n_courses} free "
                    f"courses by {n_unis} universities in the QS World University Rankings 2027 top 100: MIT, Stanford, "
                    "Harvard, Berkeley, CMU, UCL, TUM, Toronto, Tokyo and more. Not degrees."),
    "inLanguage": "en",
    "isPartOf": {"@id": "https://www.aigovops-foundation.com/#website"},
    "publisher": {"@id": "https://www.aigovops-foundation.com/#organization"},
}
_ld_text = _json.dumps(_ld, ensure_ascii=False, indent=2).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
JSONLD = '  <script type="application/ld+json">\n' + "\n".join("  " + l for l in _ld_text.splitlines()) + "\n  </script>\n"

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  {csp}
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>Free AI Programs at Bachelor's, Master's and PhD Level | AiGovOps Foundation Academy</title>
  <link rel="canonical" href="{U}" />
  <meta name="description" content="Three free self-study programs in AI, at Bachelor's, Master's and PhD level, built from {n_courses} free courses by {n_unis} universities in the QS World University Rankings 2027 top 100: MIT, Stanford, Harvard, Berkeley, CMU, UCL, TUM, Toronto, Tokyo and more. Not degrees." />
  <link rel="icon" type="image/png" sizes="32x32" href="/images/favicon-32.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="/images/apple-touch-icon.png" />
  <meta property="og:title" content="Study AI Like a Top-University Student, Free | AiGovOps Foundation Academy" />
  <meta property="og:description" content="Free Bachelor's, Master's and PhD-level programs in AI, built from {n_courses} free courses by QS top-100 universities." />
  <meta property="og:image" content="https://www.aigovops-foundation.com/images/wren/cafe-og.jpg" />
  <meta property="og:url" content="{U}" />
  <meta name="twitter:card" content="summary_large_image" />
  {css_links}<script defer data-domain="aigovops-foundation.com" src="https://plausible.io/js/script.js"></script>
<style>{STYLE}</style>
{JSONLD}</head>
<body>
{header}<main id="main-content" class="uc">
  <div class="uc-wrap">
    <section class="uc-hero" aria-labelledby="uc-h1">
      <div class="uc-hero-text">
        <p class="uc-mono uc-eyebrow"><a href="/academy.html#learn">Academy</a> · Learn · Free programs</p>
        <h1 class="uc-h1" id="uc-h1">Study AI Like a Top-University Student, Free</h1>
        <p class="uc-lede">Three self-study programs, at Bachelor's, Master's and PhD level, built only from free courses that universities in the QS World University Rankings 2027 top 100 publish for anyone. Each is laid out like a university program: foundations, a core, a specialization and a capstone.</p>
        <p class="uc-plain">No fees, no enrolling, and no degree. The learning is real; the credential isn't.</p>
        <dl class="uc-stats">{stat("Programs", 3)}{stat("Courses", n_courses)}{stat("Universities", n_unis)}{stat("Countries", 7)}</dl>
      </div>
      <nav class="uc-ladder" aria-label="The three programs">
        <p class="uc-ladder-line">Three programs, one ladder. Start at the bottom, or wherever you stand.</p>
        <div class="uc-rungs">
          <a class="uc-rung" href="#phd" data-ev="University courses: Ladder PhD"><span class="uc-rung-name"><span class="uc-mono">PhD level</span><b>To the research frontier</b></span><span class="uc-rung-count">{counts["phd"]} courses</span></a>
          <a class="uc-rung" href="#masters" data-ev="University courses: Ladder Masters"><span class="uc-rung-name"><span class="uc-mono">Master's level</span><b>Core, then a track</b></span><span class="uc-rung-count">{counts["masters"]} courses</span></a>
          <a class="uc-rung uc-rung-first" href="#bachelors" data-ev="University courses: Ladder Bachelors"><span class="uc-rung-name"><span class="uc-mono">Bachelor's level</span><b>Start here</b></span><span class="uc-rung-count"><span class="uc-mono uc-first">First rung</span>{counts["bachelors"]} courses</span></a>
        </div>
      </nav>
    </section>
  </div>

  <section class="uc-switch" id="uc-switch" aria-label="Choose a program" hidden>
    <div class="uc-wrap">
      <div class="uc-pills" role="group" aria-label="Show program">
        <button type="button" class="uc-pill" data-show="all" aria-pressed="true">All three programs</button>
        <button type="button" class="uc-pill" data-show="bachelors" aria-pressed="false">Bachelor’s</button>
        <button type="button" class="uc-pill" data-show="masters" aria-pressed="false">Master’s</button>
        <button type="button" class="uc-pill" data-show="phd" aria-pressed="false">PhD</button>
      </div>
      <p class="uc-showing" id="uc-showing" aria-live="polite"></p>
    </div>
  </section>

  <div class="uc-wrap">
{chr(10).join(program(p, i) for i, p in enumerate(PROGRAMS))}
  </div>

  <section class="uc-how" aria-labelledby="uc-how">
    <div class="uc-wrap">
      <h2 id="uc-how">How we built these programs</h2>
      <div class="uc-how-grid">{how_html}</div>
    </div>
  </section>

  <div class="uc-wrap">
    <section class="uc-next" aria-labelledby="uc-next">
      <div class="uc-next-box">
        <div class="uc-next-text">
          <p class="uc-mono uc-tag-green">Your next step</p>
          <h2 id="uc-next">Learning AI so you can govern it?</h2>
          <p>Try your first gate on one AI you already know. Ten minutes, no account.</p>
        </div>
        <a class="uc-btn uc-btn-big" href="https://community.aigovops-foundation.com/gate-check.html?src=university-courses" target="_blank" rel="noopener" data-ev="University courses: Next step Gate Check">Run the Gate Check</a>
      </div>
    </section>

    <div class="uc-fine">
      <span class="uc-aitag">Created using AI tools</span>
      <p>These are the universities' courses, not the Foundation's, and these programs are not degrees. Listing a course isn't an endorsement by the university of the Foundation, or the other way round, and we receive nothing for it. Suggest a course: <a href="mailto:bob.rapp@aigovops.community?cc=ken.johnston@aigovops.community&amp;subject=University%20AI%20course%20suggestion">email Bob and Ken</a>. Rankings: <a href="https://www.qs.com/en-us/insights/qs-world-university-rankings" target="_blank" rel="noopener">QS World University Rankings 2027 results</a>.</p>
    </div>
  </div>
</main>

{footer}<script>{SCRIPT}</script>
</body>
</html>
'''
OUT.write_text(page, encoding="utf-8")
print(f"wrote {OUT.relative_to(REPO)}: {n_courses} courses, {n_unis} universities, counts {counts}")

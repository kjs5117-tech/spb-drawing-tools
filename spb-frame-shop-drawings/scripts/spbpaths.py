"""Where everything is. One place, so no script carries a path of its own.

SKILL   this skill's folder (scripts/, eng/, assets/, editor/)
WORK    the job's working folder: set KWORK, or run from inside it. It holds
          job/            the job folder made from the IFC (KJOB names another)
          project.json    the job's title block facts (copy assets/project-example-debach.json)
          cover.png       the cover render (render_color13.py writes it)
          engsvg/         the drawings the section and plan scripts write (KENG names another)
          and whatever the build writes (review.html, sheet_index.json, mesh.pkl)
"""
import os, json

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HERE = SKILL + 'scripts/'
ASSETS = SKILL + 'assets/'
FONTS = ASSETS + 'fonts/'
BRAND = ASSETS + 'brand/'
WORK = os.path.abspath(os.environ.get('KWORK', os.getcwd())) + '/'


def work(p):
    """a path in the working folder (an absolute path is kept as it is)"""
    return p if os.path.isabs(p) else WORK + p


JOB = work(os.environ.get('KJOB', 'job')) + '/'
ENG = work(os.environ.get('KENG', 'engsvg')) + '/'


def project():
    """the job's facts for the title block and cover; the build stops if they are missing, never falls back to Debach's"""
    fn = work('project.json')
    if not os.path.exists(fn):
        raise SystemExit(f'No project.json in {WORK}. Copy {ASSETS}project-example-debach.json there and fill it in '
                         'with this job\'s facts (agree them with Kayle first).')
    return json.load(open(fn))


def asset(name):
    """a file in assets/, or a path in the working folder (a job's own engineer logo, say)"""
    return ASSETS + name if os.path.exists(ASSETS + name) else work(name)

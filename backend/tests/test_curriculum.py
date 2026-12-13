import pytest
from app import main
from app.retrieval import lessons, retrieve

CASES = [
    ('MAT-03','Convert binary 1011 to base ten'),
    ('MAT-04','Find HCF and LCM of 18 and 24'),
    ('MAT-01','How do I add fractions?'),
    ('MAT-05','Plot Cartesian coordinates'),
    ('MAT-06','Construct a perpendicular bisector'),
    ('MAT-07','What is the nth term of a sequence?'),
    ('MAT-08','What is a three figure bearing?'),
    ('MAT-09','What are alternate angles?'),
    ('MAT-10','Explain discrete and continuous data'),
    ('MAT-11','How do I reflect a point across the y axis?'),
    ('MAT-12','Find the gradient and intercept of a straight line'),
    ('MAT-02','How do I solve 2x + 3 = 11?'),
    ('MAT-13','Find profit and loss percentage'),
    ('MAT-14','Read a bus timetable across midnight'),
    ('PHY-03','What are laboratory safety rules?'),
    ('PHY-01','Why does a ship float?'),
    ('PHY-04','What is Brownian motion?'),
    ('PHY-02','What is the difference between mass and weight?'),
    ('PHY-05','How do thermometers measure temperature?'),
    ('PHY-06','Explain conduction convection radiation'),
    ('PHY-07','Explain anomalous expansion of water'),
    ('PHY-08','What is the law of reflection in plane mirrors?'),
]

@pytest.mark.parametrize('expected,question',CASES)
def test_topic_retrieval(expected,question):
    subject = 'Physics' if expected.startswith('PHY') else 'Mathematics'
    hits = retrieve(question,subject,'S1')
    assert hits and hits[0]['id'] == expected
    assert all(d['subject'] == subject and d['level'] == 'S1' for d in hits)


def test_catalog_metadata():
    docs = lessons()
    assert len({d['id'] for d in docs}) == len(docs) == 22
    for subject,count in [('Physics',8),('Mathematics',14)]:
        group = [d for d in docs if d['subject']==subject]
        assert sorted(d['curriculum']['planner_topic'] for d in group)==list(range(1,count+1))
        assert {d['term'] for d in group} == {1,2,3}
    for d in docs:
        c=d['curriculum']
        assert d['reviewed'] is False
        assert c['pdf_pages']==[p+2 for p in c['printed_pages']]
        assert all(c[k] for k in ['document','learning_goal','activity','assessment'])


def test_pedagogy_and_scope_in_prompt():
    d=next(d for d in lessons() if d['id']=='PHY-02')
    teach=main.generation_payload('Explain weight','Physics','teach',[d])['messages'][-1]['content']
    guide=main.generation_payload('Explain weight','Physics','guide',[d])['messages'][-1]['content']
    test=main.generation_payload('Explain weight','Physics','test',[d])['messages'][-1]['content']
    assert 'F=ma' in teach and 'Goal:' in teach and 'Suggested task:' not in teach
    assert d['curriculum']['activity'] in guide
    assert d['curriculum']['assessment'] in test


def test_outside_scope_no_match():
    assert retrieve('dinosaurs','Physics','S1')==[]
    assert retrieve('What is density?','Physics','S4')==[]
    assert retrieve('Give me another example','Physics','S1')==[]

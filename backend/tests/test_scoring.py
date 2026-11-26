import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from app.scoring import DATA, QUESTIONS, DIMENSIONS, calculate, validate_answers

ROOT = Path(__file__).resolve().parents[2]

def test_original_quiz_shape_and_added_option_behavior():
    assert len(QUESTIONS) == 20
    assert len(DATA["archetypes"]) == 12
    assert len(DIMENSIONS) == 6
    # The source model may include weights for an option that was later removed;
    # its prepareQuestions only pads short weight lists and does not trim them.
    assert all(len(q["weights"]) >= len(q["options"]) for q in QUESTIONS)
    assert QUESTIONS[0]["weights"][-1] == [1, 1, 1, 1, 1, 1]
    assert QUESTIONS[12]["options"][-1] == "Something else. My ₹1 lakh plan is elite."

def test_missing_answers_and_bounds():
    result = calculate({})
    assert result["scores"] == dict.fromkeys(DIMENSIONS, 0)
    assert len(result["ranked"]) == 12
    assert all(0 <= score <= 100 for score in result["scores"].values())

def test_multiselect_and_invalid_answers():
    answer = {i: [] for i in range(20)}
    answer[0] = [0, 1]
    result = calculate(answer)
    assert all(0 <= v <= 100 for v in result["scores"].values())
    assert validate_answers({str(i): [] for i in range(20)})[0] == []
    invalid = {str(i): [] for i in range(20)}
    invalid["0"] = [len(QUESTIONS[0]["options"])]
    with pytest.raises(ValueError): validate_answers(invalid)
    invalid["0"] = [0, 0]
    with pytest.raises(ValueError): validate_answers(invalid)

def test_maximum_and_minimum_score_bounds():
    assert set(calculate({})["scores"].values()) == {0}
    for dimension, score in calculate({i: [0] for i in range(20)}).get("scores", {}).items():
        assert 0 <= score <= 100, dimension

@pytest.mark.parametrize("kind", ["empty", "single", "multiselect", "last_options"])
def test_javascript_backend_scoring_parity(kind):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed to compare output with the preserved browser model.")
    if kind == "empty": answers = {i: [] for i in range(20)}
    elif kind == "single": answers = {i: [0] for i in range(20)}
    elif kind == "multiselect": answers = {i: [0, min(1, len(QUESTIONS[i]["options"])-1)] for i in range(20)}
    else: answers = {i: [len(QUESTIONS[i]["options"])-1] for i in range(20)}
    expected = calculate(answers)
    js = """
      const fs=require('fs'),vm=require('vm'); global.window=global;
      vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
      const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
      const data=input.data; SWAPersonalityModel.prepareQuestions(data);
      const result=SWAPersonalityModel.calculate(data,input.dimensions,input.answers.map(x=>new Set(x)));
      process.stdout.write(JSON.stringify({scores:result.scores,ids:result.ranked.map(x=>x.id)}));
    """
    payload = {"data": DATA, "dimensions": DIMENSIONS, "answers": [answers[i] for i in range(20)]}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", delete=False) as handle:
        handle.write(json.dumps(payload, ensure_ascii=False))
        payload_path = handle.name
    try:
        completed = subprocess.run([node, "-e", js, str(ROOT / "frontend" / "swa_personality_model.js"), payload_path], text=True, capture_output=True, check=True, timeout=15)
    finally:
        Path(payload_path).unlink(missing_ok=True)
    actual = json.loads(completed.stdout)
    assert actual["scores"] == expected["scores"]
    assert actual["ids"] == [x["id"] for x in expected["ranked"]]

def test_each_question_javascript_backend_parity():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed to compare output with the preserved browser model.")
    cases=[]
    for qi, question in enumerate(QUESTIONS):
        options={i: [] for i in range(20)}
        options[qi]=[0]
        cases.append(options)
    expected=[calculate(case) for case in cases]
    js="""
      const fs=require('fs'),vm=require('vm');global.window=global;
      vm.runInThisContext(fs.readFileSync(process.argv[1],'utf8'));
      const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));input.data.questions.forEach((q,i)=>{if(input.added[i]){q.options.push(input.added[i]);q.weights.push([1,1,1,1,1,1])}while(q.weights.length<q.options.length)q.weights.push([1,1,1,1,1,1])});
      const out=input.cases.map(a=>{const r=SWAPersonalityModel.calculate(input.data,input.dimensions,a.map(x=>new Set(x)));return {scores:r.scores,ids:r.ranked.map(x=>x.id)}});process.stdout.write(JSON.stringify(out));
    """
    payload={"data":DATA,"dimensions":DIMENSIONS,"cases":[[case[i] for i in range(20)] for case in cases],"added":{str(i):text for i,text in {
      0:"Plotting a talent of my own. My lore is different.",1:"Something else. My phone deserves its own documentary.",2:"Something else. Give me the mic and I'll explain.",3:"None of these. My personality is a limited edition.",4:"My life needs a title that hasn't been invented yet.",5:"Somewhere else. I'm claiming a different adventure.",6:"Something completely different. My algorithm knows me better.",7:"A world of my own. The writers could never.",8:"Something else. My ideal day is a different kind of vibe.",9:"I'm basically an original character. No comparisons.",10:"Something else. My spending habits are a different story.",12:"Something else. My ₹1 lakh plan is elite.",13:"Something else. My dream skill is underrated.",14:"Something else. My friends have their own lore about me.",15:"Something else. I feel most myself in my own way.",16:"Something else. I'm craving something different.",17:"Something else. People don't always get my vibe.",18:"Something else. I need a different kind of reset.",19:"My story, my rules. The rest is background noise."}.items()}}
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",suffix=".json",delete=False) as handle:
        handle.write(json.dumps(payload,ensure_ascii=False)); payload_path=handle.name
    try:
        output=subprocess.run([node,"-e",js,str(ROOT/"frontend"/"swa_personality_model.js"),payload_path],text=True,capture_output=True,check=True,timeout=15)
    finally:
        Path(payload_path).unlink(missing_ok=True)
    actual=json.loads(output.stdout)
    for result, expected_result in zip(actual,expected):
        assert result["scores"] == expected_result["scores"]
        assert result["ids"] == [x["id"] for x in expected_result["ranked"]]

from scheme_finder.agent import build_graph, run_with_answers


def test_intro_sentence_fills_profile_and_skips_those_questions():
    state = run_with_answers({"has_bank_account": True}, intro="I am a 75 year old man from a city",
                             use_langgraph=False)
    assert state["profile"]["age"] == 75
    assert "age" not in state["asked"] and "gender" not in state["asked"]
    statuses = {r["id"]: r["status"] for r in state["results"]}
    assert statuses["ayushman_senior"] == "eligible"


def test_bad_answer_asks_same_question_again():
    graph = build_graph(use_langgraph=False)
    state = graph.invoke({"profile": {}, "lang": "en", "user_message": None})
    assert state["pending_field"] == "age"
    state = graph.invoke({**state, "user_message": "no idea what you mean"})
    assert state["error"] == "retry" and state["pending_field"] == "age"
    state = graph.invoke({**state, "user_message": "34"})
    assert state["profile"]["age"] == 34 and state["pending_field"] != "age"


def test_skipping_everything_ends_with_maybe_results():
    state = run_with_answers({}, use_langgraph=False)
    assert state["done"]
    assert {r["status"] for r in state["results"]} == {"maybe"}


def test_hindi_questions():
    graph = build_graph(use_langgraph=False)
    state = graph.invoke({"profile": {}, "lang": "hi", "user_message": None})
    assert "उम्र" in state["question"]

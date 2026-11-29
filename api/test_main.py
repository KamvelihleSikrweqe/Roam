import unittest
from api.main import AssistantRequest, local_answer

class TravelPlannerTests(unittest.TestCase):
    def test_budget_plan_respects_budget(self):
        result = local_answer(AssistantRequest(message="Find me somewhere", origin="Johannesburg", budget=8000, days=3))
        self.assertIsNotNone(result["plan"])
        self.assertLessEqual(result["plan"]["estimate"], 8000)

    def test_missing_budget_asks_for_budget(self):
        result = local_answer(AssistantRequest(message="I want a weekend away", origin="Johannesburg"))
        self.assertIsNone(result["plan"])
        self.assertIn("budget", result["answer"].lower())

    def test_unrealistic_budget_does_not_invent_affordability(self):
        result = local_answer(AssistantRequest(message="Trip", origin="Johannesburg", budget=500, days=7))
        self.assertIsNone(result["plan"])
        self.assertIn("too tight", result["answer"])

if __name__ == "__main__":
    unittest.main()

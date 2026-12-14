import unittest

from ruleintel.core import Response, ResponseStatus
from ruleintel.tree import DelegationTree, ExpertNode


def na():
    return Response(ResponseStatus.NOT_APPLICABLE)


def answered(text, context):
    return Response(ResponseStatus.ANSWERED, text="hit:" + text)


class DelegationTreeTests(unittest.TestCase):
    def build(self):
        root = ExpertNode("root", lambda t, c: na())
        env = root.add(ExpertNode("environment", lambda t, c: na()))
        physics = root.add(ExpertNode("physics", answered))
        return DelegationTree(root), env, physics

    def test_unique_ownership(self):
        root = ExpertNode("root")
        a = root.add(ExpertNode("a"))
        with self.assertRaises(ValueError):
            ExpertNode("other").add(a)

    def test_backtracking_only_on_not_applicable(self):
        tree, env, physics = self.build()
        result = tree.route("force")
        self.assertEqual(result.response.status, ResponseStatus.ANSWERED)
        self.assertEqual(result.redirections, 1)
        self.assertIn("root/physics", result.visited[-1])

    def test_need_input_does_not_wander_to_a_guessing_branch(self):
        root = ExpertNode("root", lambda t, c: na())
        root.add(ExpertNode("strict", lambda t, c: Response(ResponseStatus.NEED_INPUT, missing=["mass"])))
        root.add(ExpertNode("guess", answered))
        result = DelegationTree(root).route("x")
        self.assertEqual(result.response.status, ResponseStatus.NEED_INPUT)
        self.assertFalse(any("guess" in p for p in result.visited))

    def test_failure_carries_insertion_point_and_path(self):
        root = ExpertNode("root", lambda t, c: na())
        root.add(ExpertNode("environment", lambda t, c: na()))
        tree = DelegationTree(root, redirect_budget=0)
        result = tree.route("unknown")
        self.assertEqual(result.response.status, ResponseStatus.NOT_APPLICABLE)
        self.assertIsNotNone(result.failure)
        self.assertIn("root/environment", result.failure.path[-1])
        self.assertIn(result.failure.insertion_point, {"environment", "root"})

    def test_shortcut_is_route_not_content_write(self):
        tree, env, physics = self.build()
        tree.add_shortcut("force", "physics")
        result = tree.route("force")
        self.assertEqual(result.response.status, ResponseStatus.ANSWERED)
        self.assertEqual(result.visited[0], "root/physics")


if __name__ == "__main__":
    unittest.main()

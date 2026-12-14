import unittest

from ruleintel.core import FailureRecord
from ruleintel.learning import ShadowLog
from ruleintel.shape import ShapeAbstractor


def failure(text: str, point: str = "detailed") -> FailureRecord:
    return FailureRecord(text, ("root", point), point, "unmatched phrasing")


class ShapeAbstractorTests(unittest.TestCase):
    def test_numbers_become_typed_unit_dimension_placeholders(self):
        shaped = ShapeAbstractor().abstract("速度10m/s时间5s求路程")
        self.assertIn("<NUM:velocity:m/s:L/T>", shaped)
        self.assertIn("<NUM:time:s:T>", shaped)
        self.assertNotIn("10", shaped)
        self.assertNotIn("20", shaped)

    def test_numeric_variants_of_same_physical_shape_cluster_together(self):
        log = ShadowLog()
        for text in ["速度10m/s时间5s求路程", "速度20m/s时间3s求路程"]:
            log.record_failure(failure(text), text)
        clusters = log.mine_shadow(min_frequency=2)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0].frequency, 2)
        self.assertEqual([event.text for event in clusters[0].events], ["速度10m/s时间5s求路程", "速度20m/s时间3s求路程"])

    def test_different_shape_music_does_not_enter_physics_cluster(self):
        log = ShadowLog()
        samples = [
            "速度10m/s时间5s求路程",
            "速度20m/s时间3s求路程",
            "播放音乐",
            "播放音乐",
            "播放音乐",
        ]
        for text in samples:
            log.record_failure(failure(text), text)
        clusters = log.mine_shadow(min_frequency=2)
        self.assertEqual(len(clusters), 2)
        by_frequency = sorted(cluster.frequency for cluster in clusters)
        self.assertEqual(by_frequency, [2, 3])
        for cluster in clusters:
            texts = [event.text for event in cluster.events]
            self.assertTrue(all("速度" in text for text in texts) or all(text == "播放音乐" for text in texts))

    def test_true_shape_difference_is_not_swallowed(self):
        log = ShadowLog()
        first = "速度10m/s时间5s求路程"
        second = "速度20m/s时间3s求加速度"
        log.record_failure(failure(first), first)
        log.record_failure(failure(second), second)
        self.assertNotEqual(ShadowLog.signature(first), ShadowLog.signature(second))
        self.assertEqual(log.mine_shadow(min_frequency=2), [])

    def test_negative_space_entries_remain_independent_clusters(self):
        log = ShadowLog()
        samples = [
            "速度10m/s时间5s求路程",
            "速度20m/s时间3s求路程",
            "播放音乐",
            "播放音乐",
            "盲盒甲眨眼睛",
            "盲盒甲眨眼睛",
            "星外来物无形状",
            "星外来物无形状",
        ]
        for text in samples:
            log.record_failure(failure(text), text)
        clusters = log.mine_shadow(min_frequency=2)
        self.assertEqual(len(clusters), 4)
        cluster_texts = [tuple(event.text for event in cluster.events) for cluster in clusters]
        self.assertIn(("盲盒甲眨眼睛", "盲盒甲眨眼睛"), cluster_texts)
        self.assertIn(("星外来物无形状", "星外来物无形状"), cluster_texts)
        for texts in cluster_texts:
            self.assertFalse(any("盲盒" in text or "星外来物" in text for text in texts) and any("速度" in text or text == "播放音乐" for text in texts))

    def test_abstraction_never_rewrites_shadow_evidence_text(self):
        original = "速度10m/s时间5s求路程"
        log = ShadowLog()
        event = log.record_failure(failure(original), original)
        self.assertEqual(event.text, original)
        self.assertNotEqual(event.text, ShapeAbstractor().abstract(original))
        self.assertIn("<NUM:velocity:m/s:L/T>", ShapeAbstractor().abstract(original))


if __name__ == "__main__":
    unittest.main()

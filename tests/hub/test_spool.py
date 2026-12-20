"""The hub store-and-forward queue: priority, acknowledgement, restart, and a torn write."""

from hub.spool import SPOOL_BYTES, Journal, Spool, record_bytes


def test_a_full_queue_drops_telemetry_to_keep_an_alarm() -> None:
    spool = Spool(limit=2)
    assert spool.put("telemetry", {"eid": "t1", "k": "telemetry"}) == "stored"
    assert spool.put("telemetry", {"eid": "t2", "k": "telemetry"}) == "stored"
    assert spool.put("alarm", {"eid": "a1", "code": "mains"}) == "dropped_old"
    assert [r.eid for r in spool.records] == ["t2", "a1"]
    assert spool.dropped == 1


def test_an_alarm_is_not_deleted_to_store_another_alarm() -> None:
    spool = Spool(limit=1)
    assert spool.put("alarm", {"eid": "a1"}) == "stored"
    assert spool.put("alarm", {"eid": "a2"}) == "refused"
    assert [r.eid for r in spool.records] == ["a1"]
    assert spool.refused == 1


def test_ack_removes_only_that_record_and_a_link_retries_the_rest() -> None:
    spool = Spool()
    spool.put("ack", {"eid": "c1"})
    spool.put("scene_log", {"eid": "s1"})
    assert [r.eid for r in spool.due(0)] == ["c1", "s1"]
    spool.mark_sent("c1", 0)
    spool.mark_sent("s1", 0)
    assert spool.due(0) == []
    assert spool.ack("c1") and [r.eid for r in spool.records] == ["s1"]
    for _ in range(8):
        spool.mark_sent("s1", 0)
    assert spool.due(10_000) == []
    spool.on_link()
    assert [r.eid for r in spool.due(0)] == ["s1"]


def test_restart_keeps_an_unacked_alarm_and_a_duplicate_is_not_a_second_record() -> None:
    spool = Spool()
    spool.put("alarm", {"eid": "a1", "code": "mains"})
    spool.mark_sent("a1", 0)                            # sent, no ack yet
    restarted = Spool()
    restarted.load(spool.dump())                        # power restored from the last good slot
    assert [r.eid for r in restarted.records] == ["a1"]
    assert restarted.put("alarm", {"eid": "a1"}) == "duplicate"
    assert restarted.due(0) == []                       # still inside the retry wait
    restarted.on_link()
    assert [r.eid for r in restarted.due(0)] == ["a1"]
    assert restarted.ack("missing") is False
    assert restarted.ack("a1") is True
    assert restarted.records == []


def test_a_torn_slot_keeps_the_previous_generation() -> None:
    journal = Journal()
    journal.commit('{"eid":"a1"}')
    assert journal.read() == '{"eid":"a1"}'
    journal.tear_new_slot('{"eid":"a2"}')              # power lost while the new slot was written
    assert journal.read() == '{"eid":"a1"}'
    journal.commit('{"eid":"a2"}')
    assert journal.read() == '{"eid":"a2"}'


def test_thirty_two_modules_fit_one_sample_each_and_not_a_chatter_history() -> None:
    one = record_bytes("telemetry", {"eid": "00000001", "k": "telemetry",
                                      "values": {f"input_{i}": False for i in range(1, 9)}})
    assert 32 * one < SPOOL_BYTES                       # one quiet sample from every module
    assert 32 * 8 * 10 * one > SPOOL_BYTES              # ten edges on eight inputs do not fit


def test_dump_round_trip() -> None:
    spool = Spool()
    spool.put("local_log", {"eid": "e1", "k": "local_log"})
    other = Spool()
    other.load(spool.dump())
    assert [r.eid for r in other.records] == ["e1"]
    assert other.put("local_log", {"eid": "e1", "k": "local_log"}) == "duplicate"

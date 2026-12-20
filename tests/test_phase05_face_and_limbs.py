from __future__ import annotations

import pytest

import vectorai as va


def _ids(node) -> set[str]:
    out, stack = set(), [node]
    while stack:
        n = stack.pop()
        out.add(n.id)
        stack.extend(getattr(n, "children", []) or [])
    return out


def _all_nodes(node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(getattr(n, "children", []) or [])


@pytest.mark.parametrize("shape", va.EYE_SHAPES)
def test_build_face_is_lineless_and_semantic_for_every_eye_shape(shape: str) -> None:
    st = va.FaceStyle(eye_shape=shape, sclera=shape not in ("bead", "led"))
    face = va.build_face("f", 100, 100, "determination", st)
    ids = _ids(face)
    for part in ("f_eye_l", "f_eye_r", "f_brow_l", "f_brow_r", "f_mouth", "f_mouth_cavity"):
        assert part in ids
    for n in _all_nodes(face):
        assert not n.style.stroke, f"{n.id} uses a stroke; faces must be lineless"


def test_expressions_change_multiple_components() -> None:
    st = va.FaceStyle()
    svgs = {}
    for name in ("joy", "surprise", "determination", "sadness"):
        sc = va.Scene(width=200, height=200)
        sc.add_layer("m")
        sc.add_node(va.build_face("f", 100, 100, name, st), layer_id="m")
        svgs[name] = sc.to_svg()
    assert len(set(svgs.values())) == 4
    joy = va.build_face("f", 100, 100, "joy", st)
    surprise = va.build_face("f", 100, 100, "surprise", st)
    assert joy.metadata["head_tilt_deg"] != surprise.metadata["head_tilt_deg"]


def test_face_styles_give_different_faces_for_same_expression() -> None:
    a = va.build_face("f", 0, 0, "joy", va.FaceStyle(eye_shape="oval"))
    b = va.build_face("f", 0, 0, "joy", va.FaceStyle(eye_shape="led", sclera=False, brow_style="block"))
    sa, sb = va.Scene(width=10, height=10), va.Scene(width=10, height=10)
    for sc, f in ((sa, a), (sb, b)):
        sc.add_layer("m")
        sc.add_node(f, layer_id="m")
    assert sa.to_svg() != sb.to_svg()


def test_face_rejects_unknown_inputs() -> None:
    with pytest.raises(ValueError):
        va.FaceStyle(eye_shape="triangle")
    with pytest.raises(ValueError):
        va.build_face("f", 0, 0, "ecstatic_unknown")
    with pytest.raises(ValueError):
        va.mouth_shape_d("zigzag", 0, 0, 10)


def test_limb_volume_is_one_connected_shape_and_reaches_target() -> None:
    d, ik = va.limb_volume_d((0, 0), (40, 60), 40, 40, radii=(12, 9, 8), bend_dir=1)
    assert d.startswith("M")
    assert ik["effector"] == pytest.approx((40.0, 60.0), abs=1e-3)
    # joint lies at the upper-segment length from the root
    jx, jy = ik["joint"]
    assert (jx**2 + jy**2) ** 0.5 == pytest.approx(40.0, abs=1e-2)
    d2, ik2 = va.limb_volume_d((0, 0), (40, 60), 40, 40, bend_dir=-1)
    assert ik2["joint"] != ik["joint"]


def test_invariant_parts_accept_nested_node_ids_and_explain_prose() -> None:
    ident = va.CharacterIdentity(name="T", invariant_parts=["head", "nose", "a long prose description"])
    m = va.CharacterModel(ident)
    head = va.GroupNode(id="head_group", children=[va.CircleNode(id="nose", cx=0, cy=0, r=2)])
    m.add_part("head", head)
    audit = va.audit_character_structure(m)
    missing = [e["part_id"] for e in audit["objective_errors"]]
    assert missing == ["a long prose description"]
    assert "distinctive_traits" in audit["objective_errors"][0]["message"]

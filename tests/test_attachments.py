"""aas_model.attachments: the files the package ships for its File elements."""
from aas_model.attachments import packaged
from aas_model.resource_template.modules.submodels import AP2030_LOGO, LabNameplate


def test_the_lab_nameplate_names_a_logo_the_package_ships():
    content = packaged(LabNameplate().CompanyLogo.value)
    assert content is not None and content.startswith(b"\x89PNG")


def test_only_a_bare_name_of_a_shipped_file_is_packaged():
    for value in ("", None, "missing.png", "https://example.org/" + AP2030_LOGO, "../" + AP2030_LOGO,
                  "assets/" + AP2030_LOGO, "faf31466-be1d-48bb-8658-b29642aa7289.png"):
        assert packaged(value) is None, value

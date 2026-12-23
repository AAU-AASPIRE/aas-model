"""An HTTP property's address may take variables (WoT uriVariables), as an image's its number."""

from aas_model.submodel_templates.aid import DmpProperty
from aas_model.testing import build_aid, http_interface
from aas_pydantic.submodel_templates.asset_interfaces_description import (
    Type, property_name_json_schema_Bacnet as UriVariable, uriVariables,
)

from test_aid_snmp_can import _child, _semantic, _serialized


def test_a_property_states_the_variables_of_its_address():
    http = http_interface("http://store:8333/inspection", properties={"Image": "Camera/{ImageNo}.jpg"})
    image = http.InteractionMetadata.properties.property_name["Image"]
    assert isinstance(image, DmpProperty)
    image.uriVariables = uriVariables(property_name={"ImageNo": UriVariable(id_short="ImageNo", type=Type(value="integer"))})
    written = _child(_child(_child(_child(_serialized(build_aid(http=http)), "interface_http"), "InteractionMetadata"), "properties"), "Image")
    assert _child(_child(written, "forms"), "href")["value"] == "Camera/{ImageNo}.jpg"
    variables = _child(written, "uriVariables")
    assert _semantic(variables) == "https://www.w3.org/2019/wot/td#hasUriTemplateSchema"
    assert _child(_child(variables, "ImageNo"), "type")["value"] == "integer"

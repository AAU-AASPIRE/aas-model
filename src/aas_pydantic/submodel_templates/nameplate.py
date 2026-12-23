"""Nameplate - generated from IDTA template.
Source: Digital nameplate/4/0/IDTA 02006-4-0_Template_Digital Nameplate.json
"""

from __future__ import annotations

from typing import ClassVar, Dict, List, Optional, TypeAlias
from aas_pydantic import (
    File, MultiLanguageProperty, Property, Submodel, SubmodelElementCollection, SubmodelElementList,
)
from aas_pydantic.aas_model import AasIdString

class UniqueProductIdentifier(Property):
    id_short: AasIdString = "UniqueProductIdentifier"
    semantic_id: str = "0112//2///61360_7#CBA055#001"
    description: str = "unique string of characters for the identification of a product, that also enables a web link to the digital product passport"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "unique product identifier"}
    value_type: str = "xs:anyURI"

class ProductBatchOrLotId(Property):
    id_short: AasIdString = "ProductBatchOrLotId"
    semantic_id: str = "0112//2///61360_7#CBA056#001"
    description: str = "unique global identification of a product batch or lot using an uniform resource identifier (URI)"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "product batch or lot id"}
    value_type: str = "xs:anyURI"

class ProductTypeId(Property):
    id_short: AasIdString = "ProductTypeId"
    semantic_id: str = "0112//2///61360_7#CBA057#001"
    description: str = "unique global identification of a product type using an uniform resource identifier (URI)"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "product type id"}
    value_type: str = "xs:anyURI"

class ManufacturerName(MultiLanguageProperty):
    id_short: AasIdString = "ManufacturerName"
    semantic_id: str = "0112//2///61360_7#CBA031#001"
    description: str = "designation of the entity, company or organization responsible for the manufacturing of the product"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "manufacturer name"}

class ManufacturerId(Property):
    id_short: AasIdString = "ManufacturerId"
    semantic_id: str = "0112//2///61360_7#CBA032#001"
    description: str = "fully qualified domain name of the manufacturer of a product using a uniform resource identifier (URI)\n\nNOTE: The URI comprises the URL and the URN"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "manufacturer id"}
    value_type: str = "xs:anyURI"

class StreetName(MultiLanguageProperty):
    id_short: AasIdString = "StreetName"
    semantic_id: str = "0112//2///61360_7#CBA072#001"
    description: str = "street name of the building where an organization is located"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "street name"}

class StreetNo(Property):
    id_short: AasIdString = "StreetNo"
    semantic_id: str = "0112//2///61360_7#CBA093#001"
    description: str = "identification number of an entrance to a building related to a domain defined by the street as issued by the local authorities\n\nsynonym: house number"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "street number"}
    value_type: str = "xs:string"

class PostalCode(Property):
    id_short: AasIdString = "PostalCode"
    semantic_id: str = "0112//2///61360_7#CBA073#001"
    description: str = "zip/postal code of the area in which an organization is located"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "ZIP/postal code"}
    value_type: str = "xs:string"

class CityName(MultiLanguageProperty):
    id_short: AasIdString = "CityName"
    semantic_id: str = "0112//2///61360_7#CBA076#001"
    description: str = "city or town where the company or organization is located"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "city name"}

class CountryCode(Property):
    id_short: AasIdString = "CountryCode"
    semantic_id: str = "0112//2///61360_7#CBA015#001"
    description: str = "two-letter country code (ISO 3166-1 alpha-2 code)\n\nNOTE: a value list with all country codes is available in IEC CDD, IRDI 0112//2///61360_7#CEA008#001"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "country code"}
    value_type: str = "xs:string"

class AddressInformation(SubmodelElementCollection):
    id_short: AasIdString = "AddressInformation"
    semantic_id: str = "0112//2///61360_7#AAS002#002"
    description: str = "properties providing the manufacturer contact information\n\nNOTE: The manufacturer contact information of the type plate, if defined by regulations."
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "manufacturer contact information"}
    StreetName: Optional[StreetName_t] = None
    StreetNo: Optional[StreetNo_t] = None
    PostalCode: PostalCode_t
    CityName: CityName_t
    CountryCode: CountryCode_t

class TypeNameOfProduct(MultiLanguageProperty):
    id_short: AasIdString = "TypeNameOfProduct"
    semantic_id: str = "0112//2///61360_7#CBA037#001"
    description: str = "first level of a product description hierarchy as defined by the manufacturer, characterizing the article or product based on its usage, operation principle and its fabricated form\n\nsynonym: ManufacturerProductRoot"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "type name of product"}

class FamilyNameOfProduct(MultiLanguageProperty):
    id_short: AasIdString = "FamilyNameOfProduct"
    semantic_id: str = "0112//2///61360_7#CBA038#001"
    description: str = "second level of a product description hierarchy as defined by the manufacturer, classifying the article or product based on a manufacturer-specific nomenclature \n\nsynonym: ManufacturerProductFamily"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "family name of product"}

class ModelNameOfProduct(MultiLanguageProperty):
    id_short: AasIdString = "ModelNameOfProduct"
    semantic_id: str = "0112//2///61360_7#CBA039#001"
    description: str = "third level of a product description hierarchy as defined by the manufacturer, being the article or product designation under which the article or product is marketed\n\nNOTE: If there are more or fewer levels in the product description hierarchy, this property is used for the lowest level.\n\nsynonym: ManufacturerProductDesignation"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "model name of product"}

class CodeOfProduct(Property):
    id_short: AasIdString = "CodeOfProduct"
    semantic_id: str = "0112//2///61360_7#CBA040#001"
    description: str = "combination of numbers and letters used to identify the type of product (product type)\n\nNOTE: CodeOfProduct may complement the property ModelNameOfProduct\n\nExample: Descriptive type code containing the exact specifications of the product"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "code of product"}
    value_type: str = "xs:string"

class OrderCodeOfProduct(Property):
    id_short: AasIdString = "OrderCodeOfProduct"
    semantic_id: str = "0112//2///61360_7#CBA041#001"
    description: str = "unique combination of numbers and letters used to configure and order the product instance\n\nsynonym: OrderCodeOfManufacturer, config ID"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "order code of product"}
    value_type: str = "xs:string"

class ArticleNumber(Property):
    id_short: AasIdString = "ArticleNumber"
    semantic_id: str = "0112//2///61360_7#CBA042#001"
    description: str = "alphanumeric character sequence identifying a manufactured, non-configurable product\n\nsynonym: ProductArticleNumberOfManufacturer"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "article number"}
    value_type: str = "xs:string"

class SerialNumber(Property):
    id_short: AasIdString = "SerialNumber"
    semantic_id: str = "0112//2///61360_7#CBA050#001"
    description: str = "unique combination of numbers and letters used to identify the instance of a device or entity once it has been manufactured"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "serial number"}
    value_type: str = "xs:string"

class DateOfManufacture(Property):
    id_short: AasIdString = "DateOfManufacture"
    semantic_id: str = "0112//2///61360_7#CBA051#001"
    description: str = "date when an item was manufactured\n\nNOTE: The format for date is the lexical representation according to ISO 8601, i.e. \"YYYY-MM-DD\" with optional time zone"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "date of manufacture"}
    value_type: str = "xs:date"

class HardwareVersion(Property):
    id_short: AasIdString = "HardwareVersion"
    semantic_id: str = "0112//2///61360_7#CBA047#001"
    description: str = "current version of the hardware of the product"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "hardware version"}
    value_type: str = "xs:string"

class FirmwareVersion(Property):
    id_short: AasIdString = "FirmwareVersion"
    semantic_id: str = "0112//2///61360_7#CBA048#001"
    description: str = "current version of the firmware of the product"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "firmware version"}
    value_type: str = "xs:string"

class SoftwareVersion(Property):
    id_short: AasIdString = "SoftwareVersion"
    semantic_id: str = "0112//2///61360_7#CBA046#001"
    description: str = "current version of the software used by the product"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "software version"}
    value_type: str = "xs:string"

class CountryOfOrigin(Property):
    id_short: AasIdString = "CountryOfOrigin"
    semantic_id: str = "0112//2///61360_7#CBA034#001"
    description: str = "country where the product was manufactured\n\nNOTE: two-letter country code in accordance with ISO 3166-1 (alpha-2 code) to be used; a value list with all country codes is available in IEC CDD, IRDI 0112//2///61360_7#CEA008#001"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "country of origin"}
    value_type: str = "xs:string"

class FacilityId(Property):
    id_short: AasIdString = "FacilityId"
    semantic_id: str = "https://admin-shell.io/idta/cds/facilityId/1/0"
    description: str = "unique string of characters for the identification of locations or buildings involved in a product\u2019s value chain or used by actors involved in a product\u2019s value chain\n\nNOTE: Typically, this should be the same identifier as used in the DPP metadata submodel template."
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "facility id"}
    value_type: str = "xs:string"

class CompanyLogo(File):
    id_short: AasIdString = "CompanyLogo"
    semantic_id: str = "0112//2///61360_7#CBA033#001"
    description: str = "graphical symbol used to represent a manufacturer, a company, an organisation or a product\n\nNOTE: The use of common image file formats (e.g. JPG, PNG) is recommended."
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "company logo"}

class TypeOfConformityRegulation(Property):
    id_short: AasIdString = "TypeOfConformityRegulation"
    semantic_id: str = "0112//2///61360_7#CBA276#001"
    description: str = "classification of a certificate or approval document according to the regulations against which the conformity of an entity is tested\n\nsynonym: MarkingName"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "type of conformity regulation or certification"}
    value_type: str = "xs:string"

class IdentifierOfCertificate(Property):
    id_short: AasIdString = "IdentifierOfCertificate"
    semantic_id: str = "0112//2///61360_7#CBA279#001"
    description: str = "alphanumeric character sequence identifying a certificate, approval, declaration or license\n\nNOTE: to be entered without spaces \n\nsynonym: DesignationOfCertificateOrApproval"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "identifier of certificate, approval, declaration or license"}
    value_type: str = "xs:string"

class CertificateSupplement(Property):
    id_short: AasIdString = "CertificateSupplement"
    semantic_id: str = "https://admin-shell.io/idta/cds/CertificateSupplement/1"
    description: str = "running number or designation of a supplement/amendment issued to an existing certificate, approval, declaration or license"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "designation of supplement to certificate, approval, declaration or license"}
    value_type: str = "xs:string"

class DateOfIssue(Property):
    id_short: AasIdString = "DateOfIssue"
    semantic_id: str = "0112//2///61360_7#CBA284#001"
    description: str = "date when a document was issued\n\nNOTE 1: The format for date is the lexical representation allowed by ISO 8601, i. e. \"YYYY-MM-DD\" with optional time zone.\n\nNOTE 2: The date of issue is normally the date, when the document becomes valid.\n\nsynonym: IssueDate"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "date of issue"}
    value_type: str = "xs:date"

class EndOfValidity(Property):
    id_short: AasIdString = "EndOfValidity"
    semantic_id: str = "0112//2///61360_7#CBA286#001"
    description: str = "date when a document becomes invalid\n\nNOTE: The format for date is the lexical representation allowed by ISO 8601, i. e. \"YYYY-MM-DD\" with optional time zone.\n\nsynonym: ExpiryDate"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "end of validity"}
    value_type: str = "xs:date"

class MarkingFile(File):
    id_short: AasIdString = "MarkingFile"
    semantic_id: str = "0112//2///61360_7#CBA290#001"
    description: str = "graphical symbol defined by and indicating conformance to a particular directive, standard or specification"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "marking file"}

class AdditionalMarkingText(MultiLanguageProperty):
    id_short: AasIdString = "AdditionalMarkingText"
    semantic_id: str = "0112//2///61360_7#CBA292#001"
    description: str = "additional plain text on a name plate indicating conformance to a particular directive, standard or specification\n\nsynonym: MarkingAdditionalText"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "additional marking text"}

class Marking(SubmodelElementCollection):
    semantic_id: str = "0112//2///61360_7#AAS009#001"
    description: str = "properties characterizing a marking or a certificate supplied or associated with a device or entity"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "marking"}
    TypeOfConformityRegulation: TypeOfConformityRegulation_t
    IdentifierOfCertificate: Optional[IdentifierOfCertificate_t] = None
    CertificateSupplement: Optional[CertificateSupplement_t] = None
    DateOfIssue: Optional[DateOfIssue_t] = None
    EndOfValidity: Optional[EndOfValidity_t] = None
    MarkingFile: MarkingFile_t
    AdditionalMarkingText: Optional[AdditionalMarkingText_t] = None

class Markings(SubmodelElementList):
    id_short: AasIdString = "Markings"
    semantic_id: str = "0112//2///61360_7#AAS006#001"
    description: str = "collection of several markings relevant to the product\n\nNOTE: CE marking is declared as mandatory according to EU Blue Guide"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "markings"}
    type_value_list_element: str = "SubmodelElementCollection"
    order_relevant: bool = False
    ITEM_CARDINALITY: ClassVar[str] = 'OneToMany'
    item_type: ClassVar = Marking
    value: List[Marking] = []

class Nameplate(Submodel):
    id_short: AasIdString = "Nameplate"
    semantic_id: str = "https://admin-shell.io/idta/cds/nameplate/4"
    description: str = "Contains the nameplate information attached to the product"
    TEMPLATE_DISPLAY_NAME: ClassVar[Dict[str, str]] = {"en": "Nameplate"}
    VERSION: ClassVar[str] = "4"
    REVISION: ClassVar[str] = "0"
    UniqueProductIdentifier: Optional[UniqueProductIdentifier_t] = None
    ProductBatchOrLotId: Optional[ProductBatchOrLotId_t] = None
    ProductTypeId: Optional[ProductTypeId_t] = None
    ManufacturerName: ManufacturerName_t
    ManufacturerId: Optional[ManufacturerId_t] = None
    AddressInformation: AddressInformation_t
    TypeNameOfProduct: Optional[TypeNameOfProduct_t] = None
    FamilyNameOfProduct: Optional[FamilyNameOfProduct_t] = None
    ModelNameOfProduct: Optional[ModelNameOfProduct_t] = None
    CodeOfProduct: Optional[CodeOfProduct_t] = None
    OrderCodeOfProduct: Optional[OrderCodeOfProduct_t] = None
    ArticleNumber: Optional[ArticleNumber_t] = None
    SerialNumber: Optional[SerialNumber_t] = None
    DateOfManufacture: Optional[DateOfManufacture_t] = None
    HardwareVersion: Optional[HardwareVersion_t] = None
    FirmwareVersion: Optional[FirmwareVersion_t] = None
    SoftwareVersion: Optional[SoftwareVersion_t] = None
    CountryOfOrigin: Optional[CountryOfOrigin_t] = None
    FacilityId: Optional[FacilityId_t] = None
    CompanyLogo: Optional[CompanyLogo_t] = None
    Markings: Optional[Markings_t] = None

# alias so field ``StreetName_t`` can name a class of the same id_short
StreetName_t: TypeAlias = StreetName
# alias so field ``StreetNo_t`` can name a class of the same id_short
StreetNo_t: TypeAlias = StreetNo
# alias so field ``PostalCode_t`` can name a class of the same id_short
PostalCode_t: TypeAlias = PostalCode
# alias so field ``CityName_t`` can name a class of the same id_short
CityName_t: TypeAlias = CityName
# alias so field ``CountryCode_t`` can name a class of the same id_short
CountryCode_t: TypeAlias = CountryCode
# alias so field ``TypeOfConformityRegulation_t`` can name a class of the same id_short
TypeOfConformityRegulation_t: TypeAlias = TypeOfConformityRegulation
# alias so field ``IdentifierOfCertificate_t`` can name a class of the same id_short
IdentifierOfCertificate_t: TypeAlias = IdentifierOfCertificate
# alias so field ``CertificateSupplement_t`` can name a class of the same id_short
CertificateSupplement_t: TypeAlias = CertificateSupplement
# alias so field ``DateOfIssue_t`` can name a class of the same id_short
DateOfIssue_t: TypeAlias = DateOfIssue
# alias so field ``EndOfValidity_t`` can name a class of the same id_short
EndOfValidity_t: TypeAlias = EndOfValidity
# alias so field ``MarkingFile_t`` can name a class of the same id_short
MarkingFile_t: TypeAlias = MarkingFile
# alias so field ``AdditionalMarkingText_t`` can name a class of the same id_short
AdditionalMarkingText_t: TypeAlias = AdditionalMarkingText
# alias so field ``UniqueProductIdentifier_t`` can name a class of the same id_short
UniqueProductIdentifier_t: TypeAlias = UniqueProductIdentifier
# alias so field ``ProductBatchOrLotId_t`` can name a class of the same id_short
ProductBatchOrLotId_t: TypeAlias = ProductBatchOrLotId
# alias so field ``ProductTypeId_t`` can name a class of the same id_short
ProductTypeId_t: TypeAlias = ProductTypeId
# alias so field ``ManufacturerName_t`` can name a class of the same id_short
ManufacturerName_t: TypeAlias = ManufacturerName
# alias so field ``ManufacturerId_t`` can name a class of the same id_short
ManufacturerId_t: TypeAlias = ManufacturerId
# alias so field ``AddressInformation_t`` can name a class of the same id_short
AddressInformation_t: TypeAlias = AddressInformation
# alias so field ``TypeNameOfProduct_t`` can name a class of the same id_short
TypeNameOfProduct_t: TypeAlias = TypeNameOfProduct
# alias so field ``FamilyNameOfProduct_t`` can name a class of the same id_short
FamilyNameOfProduct_t: TypeAlias = FamilyNameOfProduct
# alias so field ``ModelNameOfProduct_t`` can name a class of the same id_short
ModelNameOfProduct_t: TypeAlias = ModelNameOfProduct
# alias so field ``CodeOfProduct_t`` can name a class of the same id_short
CodeOfProduct_t: TypeAlias = CodeOfProduct
# alias so field ``OrderCodeOfProduct_t`` can name a class of the same id_short
OrderCodeOfProduct_t: TypeAlias = OrderCodeOfProduct
# alias so field ``ArticleNumber_t`` can name a class of the same id_short
ArticleNumber_t: TypeAlias = ArticleNumber
# alias so field ``SerialNumber_t`` can name a class of the same id_short
SerialNumber_t: TypeAlias = SerialNumber
# alias so field ``DateOfManufacture_t`` can name a class of the same id_short
DateOfManufacture_t: TypeAlias = DateOfManufacture
# alias so field ``HardwareVersion_t`` can name a class of the same id_short
HardwareVersion_t: TypeAlias = HardwareVersion
# alias so field ``FirmwareVersion_t`` can name a class of the same id_short
FirmwareVersion_t: TypeAlias = FirmwareVersion
# alias so field ``SoftwareVersion_t`` can name a class of the same id_short
SoftwareVersion_t: TypeAlias = SoftwareVersion
# alias so field ``CountryOfOrigin_t`` can name a class of the same id_short
CountryOfOrigin_t: TypeAlias = CountryOfOrigin
# alias so field ``FacilityId_t`` can name a class of the same id_short
FacilityId_t: TypeAlias = FacilityId
# alias so field ``CompanyLogo_t`` can name a class of the same id_short
CompanyLogo_t: TypeAlias = CompanyLogo
# alias so field ``Markings_t`` can name a class of the same id_short
Markings_t: TypeAlias = Markings
# ── Resolve forward references (Pydantic circular refs) ──
UniqueProductIdentifier.model_rebuild()
ProductBatchOrLotId.model_rebuild()
ProductTypeId.model_rebuild()
ManufacturerName.model_rebuild()
ManufacturerId.model_rebuild()
StreetName.model_rebuild()
StreetNo.model_rebuild()
PostalCode.model_rebuild()
CityName.model_rebuild()
CountryCode.model_rebuild()
AddressInformation.model_rebuild()
TypeNameOfProduct.model_rebuild()
FamilyNameOfProduct.model_rebuild()
ModelNameOfProduct.model_rebuild()
CodeOfProduct.model_rebuild()
OrderCodeOfProduct.model_rebuild()
ArticleNumber.model_rebuild()
SerialNumber.model_rebuild()
DateOfManufacture.model_rebuild()
HardwareVersion.model_rebuild()
FirmwareVersion.model_rebuild()
SoftwareVersion.model_rebuild()
CountryOfOrigin.model_rebuild()
FacilityId.model_rebuild()
CompanyLogo.model_rebuild()
TypeOfConformityRegulation.model_rebuild()
IdentifierOfCertificate.model_rebuild()
CertificateSupplement.model_rebuild()
DateOfIssue.model_rebuild()
EndOfValidity.model_rebuild()
MarkingFile.model_rebuild()
AdditionalMarkingText.model_rebuild()
Marking.model_rebuild()
Markings.model_rebuild()
Nameplate.model_rebuild()

from pruevia_collectors.providers.dr_simi_catalog import DrSimiCatalogAdapter, study_to_record

STUDY = {"estudio_id": 483, "clave_estudio": "483", "estudio": "17 alfa hidroxiprogesterona", "categoria": "Estudios Clínicos",
         "subcategoria": "Estudios Clínicos", "indicaciones": "No requiere ayuno.", "orden_medica": "", "gabinete": False,
         "fecha_modifico": "19/11/2026", "activo": True}


def unit(unit_id, state, price, city="Puebla", study_id=483, active=True):
    return {"estudio_id": study_id, "unidad_id": unit_id, "unidad": f"Unidad {unit_id}", "estado_id": state,
            "ciudad": city, "precio": price, "activo": active, "realiza_en_unidad": True}


def test_keeps_only_puebla_units_and_uniform_price():
    record = study_to_record(STUDY, [unit(1, 21, "324"), unit(2, 21, "324.00"), unit(3, 48, "999")])

    assert record is not None
    assert record.external_record_id == "483"
    assert record.payload["prices"] == {"regular": 32400}
    assert [u["unit_id"] for u in record.payload["unit_prices"]] == [1, 2]
    assert record.payload["price_varies_by_unit"] is False


def test_varying_prices_do_not_claim_a_single_regular_price():
    record = study_to_record(STUDY, [unit(1, 21, "324"), unit(2, 21, "350")])

    assert record.payload["prices"] == {}
    assert record.payload["price_varies_by_unit"] is True
    assert record.payload["price_range_minor"] == {"min": 32400, "max": 35000}


def test_study_without_priced_puebla_unit_is_not_evidence():
    assert study_to_record(STUDY, [unit(3, 48, "324"), unit(1, 21, "0"), unit(2, 21, "324", active=False)]) is None


class FakeClient:
    def __init__(self):
        self.unit_calls = []

    def categories(self):
        return [{"categoria_id": 12, "categoria": "Estudios Clínicos", "activo": True},
                {"categoria_id": 15, "categoria": "JUGUETE", "activo": True}]

    def studies(self, category_id):
        assert category_id == 12, "non-clinical categories must not be requested"
        return [STUDY, dict(STUDY), {**STUDY, "estudio_id": 484, "activo": False}]

    def units_for_study(self, study_id):
        self.unit_calls.append(study_id)
        return [unit(1, 21, "324", study_id=study_id)]


def test_adapter_skips_non_clinical_categories_duplicates_and_inactive_studies():
    client = FakeClient()

    records = list(DrSimiCatalogAdapter(client).collect())

    assert [r.external_record_id for r in records] == ["483"]
    assert client.unit_calls == [483]

import unittest
from rules import (
    fire_risk, exits_table_a6, max_walk_extinguisher, height_band,
    stair_type, required_systems, horizontal_width_total, vertical_width_simultaneous, summarize
)


def measure(data, label):
    return next(x for x in data['medidas'] if x['medida'] == label)


class RulesTests(unittest.TestCase):
    def test_risk_thresholds(self):
        self.assertEqual(fire_risk(500, 300), 'Baixo')
        self.assertEqual(fire_risk(501, 300), 'Médio')
        self.assertEqual(fire_risk(500, 301), 'Médio')
        self.assertEqual(fire_risk(1000, 1200), 'Médio')
        self.assertEqual(fire_risk(1001, 300), 'Alto')
        self.assertEqual(fire_risk(500, 1201), 'Alto')

    def test_a6_thresholds(self):
        self.assertEqual([exits_table_a6(x) for x in (50, 51, 500, 501, 1000, 1001)], [1, 2, 2, 3, 3, 4])
        self.assertIsNone(exits_table_a6(0))

    def test_extinguishers(self):
        self.assertEqual([max_walk_extinguisher(x) for x in ('Baixo','Médio','Alto')], [25,20,15])

    def test_height_band(self):
        self.assertEqual(height_band(14, 4), '12 < H ≤ 30 m')
        self.assertEqual(height_band(0, 1), 'Térrea')

    def test_stair_a12(self):
        self.assertEqual(stair_type('a2', 5, 2)['sigla'], 'AB')
        self.assertEqual(stair_type('a2', 14, 4)['sigla'], 'EP')
        self.assertEqual(stair_type('a2', 31, 10)['sigla'], 'PF')
        self.assertIsNone(stair_type(None, 14, 4)['sigla'])
        self.assertIsNone(stair_type('a2', 0, 1)['sigla'])

    def test_widths_a2(self):
        self.assertEqual(horizontal_width_total(120, 'a2'), 1.2)
        self.assertEqual(horizontal_width_total(501, 'a2'), 1.8)
        self.assertEqual(vertical_width_simultaneous(688, 4, 'a2'), 2.24)
        self.assertIsNone(vertical_width_simultaneous(688,4,'b2'))

    def test_case_e_14m(self):
        req = required_systems('E-1', 1912, 14, 4, 'Médio')
        self.assertEqual(req['tabela'], 'IT 01/I, Tabela 4E')
        for label in ('Hidrantes ou mangotinhos', 'Alarme de incêndio', 'Extintores', 'Brigada de incêndio'):
            self.assertEqual(measure(req,label)['situacao'],'Exigido')
        for label in ('Chuveiros automáticos','Detecção automática'):
            self.assertEqual(measure(req,label)['situacao'],'Não indicado na tabela-base')
        self.assertEqual(measure(req,'Compartimentação vertical')['situacao'],'Condicional')
        self.assertEqual(measure(req,'Programa de segurança (PSIE)')['situacao'],'Exigido')

    def test_case_d_14m(self):
        req = required_systems('D-1', 1912, 14, 4, 'Médio')
        self.assertEqual(measure(req,'Alarme de incêndio')['situacao'],'Exigido')
        self.assertEqual(measure(req,'SPDA')['situacao'],'Exigido')

    def test_small_e(self):
        req = required_systems('E-1', 700, 8, 2, 'Baixo')
        self.assertIn('Tabela 4',req['tabela'])
        self.assertEqual(measure(req, 'Hidrantes ou mangotinhos')['situacao'], 'Não indicado na tabela-base')
        self.assertEqual(measure(req, 'Saídas de emergência')['situacao'], 'Exigido')

    def test_large_e(self):
        req = required_systems('E-1', 10000, 31, 9, 'Alto')
        self.assertEqual(measure(req,'Chuveiros automáticos')['situacao'],'Exigido')
        self.assertEqual(measure(req,'Detecção automática')['situacao'],'Exigido')

    def test_case_603(self):
        ans = dict(name='Caso 603', occupation='E-1 — Ensino superior / salas de aula', floors=2,
                   floor_1_pop=417, floor_2_pop=186, area=1177.83, height=3.7, mixed='Não',
                   profile_check='Sim — condições do perfil a2 confirmadas')
        r = summarize(ans)
        self.assertEqual(r['populacao_total'], 603)
        self.assertEqual(r['risco'], 'Médio')
        self.assertEqual([x['saidas_horizontais_minimas_A6'] for x in r['populacao_por_pavimento']], [2,2])
        self.assertEqual(r['escada_tipo']['sigla'], 'AB')

    def test_case_falem(self):
        ans = dict(name='FALEM', occupation='E-1 — Ensino superior / salas de aula', floors=4,
                   floor_1_pop=172,floor_2_pop=172,floor_3_pop=172,floor_4_pop=172,
                   area=1912, height=14, mixed='Não', profile_check='Sim — condições do perfil a2 confirmadas',
                   evacuation='Simultâneo', basement='Não')
        r = summarize(ans)
        self.assertEqual(r['populacao_total'],688)
        self.assertEqual(r['escada_tipo']['sigla'],'EP')
        self.assertEqual(r['largura_vertical_total_referencia_m'],2.24)
        self.assertEqual(r['sistemas']['tabela'],'IT 01/I, Tabela 4E')
        self.assertNotIn('2 escadas',r['numero_escadas'])

    def test_mixed_not_overconfident(self):
        ans = dict(occupation='E-1 — Ensino superior / salas de aula', floors=1, floor_1_pop=500,
                   area=1912,height=0,mixed='Sim', secondary_occupation='F-1 — Bibliotecas / arquivos',
                   secondary_area=250)
        r = summarize(ans)
        self.assertIsNone(r['risco'])
        self.assertTrue(r['percentual_uso_secundario'] > 10)
        self.assertTrue(all(x['situacao']=='Pendente' for x in r['sistemas']['medidas']))

    def test_non_implemented_group(self):
        req = required_systems('F-1',1000,14,4,'Alto')
        self.assertTrue(all(x['situacao']=='Pendente' for x in req['medidas']))

if __name__ == '__main__':
    unittest.main()

"""Analytical references checked against small hand-solvable queueing examples."""
import unittest
from spe_sim.theory import reference
from tests.trace_utils import print_table


def case(model, alpha, servers, capacity):
    return dict(kind="single", model=model, alpha=alpha,
                resources={"Queue":dict(c=servers,B=capacity,mean_service_s=.1)})


class TheoryTests(unittest.TestCase):
    def test_mm1_known_values(self):
        actual = reference(case("MM1",5,1,None))
        expected = dict(R=.2,W=.1,U_max=.5,X=5,L=1,Lq=.5,P_drop=0)
        for metric,value in expected.items():self.assertAlmostEqual(actual[metric],value)
        print_table("M/M/1 reference: lambda=5/s, mu=10/s",
                    ["Metric", "Calculated", "Expected"],
                    [[key,round(actual[key],6),value] for key,value in expected.items()])

    def test_unstable_infinite_buffer_has_no_steady_state_reference(self):
        for alpha in (10,12):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                reference(case("MM1",alpha,1,None))

    def test_mm1k_equal_rates(self):
        # With lambda=mu, the six states 0..5 have equal probability.
        actual=reference(case("MM1K",10,1,5))
        self.assertAlmostEqual(actual["P_drop"],1/6)
        self.assertAlmostEqual(actual["L"],2.5)
        self.assertAlmostEqual(actual["R"],.3)

    def test_infinite_servers(self):
        actual=reference(case("MMinf",20,None,None))
        self.assertAlmostEqual(actual["R"],.1)
        self.assertAlmostEqual(actual["L"],2)
        self.assertEqual(actual["Lq"],0)
        self.assertIsNone(actual["U_max"])

    def test_loss_system_erlang_b(self):
        # c=B=3, offered load=1.5: weights 1,1.5,1.125,0.5625.
        actual=reference(case("MMnn",15,3,3))
        self.assertAlmostEqual(actual["P_drop"],9/67)
        self.assertAlmostEqual(actual["R"],.1)
        self.assertEqual(actual["Lq"],0)

    def test_mmc_erlang_c(self):
        actual=reference(case("MMc",15,3,None))
        self.assertAlmostEqual(actual["Lq"],9/38)
        self.assertAlmostEqual(actual["R"],11/95)
        self.assertAlmostEqual(actual["U_max"],.5)

    def test_mmck_small_birth_death_chain(self):
        # c=2,B=3,lambda=mu=10: weights 1,1,0.5,0.25.
        actual=reference(case("MMcK",10,2,3))
        for metric,value in dict(P_drop=1/11,L=1,Lq=1/11,R=.11,W=.01,U_max=5/11).items():
            self.assertAlmostEqual(actual[metric],value)

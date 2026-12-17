import copy,json,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
from darwin_compare.__main__ import compare,exact_tail

def fixture(candidate=80,n=12):
    a={k:"sha256:"+"a"*64 for k in ("workload","environment","result")}
    return dict(schema_version=1,baseline=a|{"label":"old"},candidate=a|{"label":"new"},
                pairs=[dict(id=str(i),order="AB" if i%2 else "BA",baseline_ns=100,candidate_ns=candidate) for i in range(n)])

class Tests(unittest.TestCase):
    def test_improvement_and_pvalue(self):
        result=compare(fixture())
        self.assertEqual(result["verdict"],"IMPROVEMENT")
        self.assertEqual(result["median_ratio"],0.8)
        self.assertEqual(result["p_faster"],float(Fraction(1,4096)))
        self.assertEqual(exact_tail(3,4),Fraction(5,16))
    def test_regression(self):
        self.assertEqual(compare(fixture(120))["verdict"],"REGRESSION")
    def test_equal_and_exact_threshold(self):
        for t in (95,100,105):
            self.assertEqual(compare(fixture(t))["verdict"],"INCONCLUSIVE")
    def test_too_few_or_unbalanced(self):
        data=fixture()
        for row in data["pairs"]: row["order"]="AB"
        for x in (fixture(n=1),data):
            self.assertEqual(compare(x)["verdict"],"INCONCLUSIVE")
    def test_declared_output_mismatch(self):
        data=fixture()
        data["candidate"]["result"]="sha256:"+"b"*64
        result=compare(data)
        self.assertEqual(result["verdict"],"BLOCKED")
        self.assertNotIn("median_ratio",result)
    def test_row_order_deterministic(self):
        data=fixture()
        inv=copy.deepcopy(data);inv["pairs"].reverse()
        self.assertEqual(compare(data),compare(inv))
    def test_bool_zero_nan_and_duplicate(self):
        for bad in (0,True,-1,float("nan"),float("inf"),1.5):
            data=fixture();data["pairs"][0]["baseline_ns"]=bad
            with self.assertRaises(ValueError):compare(data)
        data=fixture();data["pairs"][1]["id"]="0"
        with self.assertRaises(ValueError):compare(data)
    def test_cli_exit_codes_and_duplicate_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.json"
            cmd=[sys.executable,"-m","darwin_compare",str(p)]
            for data,code in ((fixture(),0),(fixture(120),1),(fixture(100),4)):
                p.write_text(json.dumps(data))
                result=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertIn("verdict",json.loads(result.stdout))
            p.write_text('{"schema_version":1,"schema_version":1}')
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)

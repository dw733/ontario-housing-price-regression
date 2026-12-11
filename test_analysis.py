import importlib.util
from pathlib import Path
import unittest
import numpy as np
import pandas as pd

spec=importlib.util.spec_from_file_location("housing_analysis",Path(__file__).with_name("analysis.py"))
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
class HousingTests(unittest.TestCase):
    def test_demo_bytes_match_the_published_evidence(self):
        import hashlib
        import json
        root = Path(__file__).parent
        digest = hashlib.sha256((root / 'data/demo_housing.csv').read_bytes()).hexdigest()
        evidence = json.loads((root / 'results/demo/evidence.json').read_text())
        self.assertEqual(digest, evidence['source']['sha256'])

    def setUp(self):self.raw=pd.read_csv(Path(__file__).parent/"data/demo_housing.csv")
    def test_answer_derived_columns_never_enter_the_features(self):
        raw=self.raw.assign(zolo_estimate=self.raw.price,price_per_sqft=self.raw.price/self.raw.sqft,future_sale_price=self.raw.price)
        frame,audit=h.prepare(raw)
        self.assertNotIn("zolo_estimate",h.FEATURES)
        self.assertEqual(set(audit["ignored_columns"]),{"zolo_estimate","price_per_sqft","future_sale_price"})
        original,_=h.prepare(self.raw)
        pd.testing.assert_frame_equal(frame[h.FEATURES],original[h.FEATURES])
    def test_dates_or_geographic_groups_do_not_cross_blocks(self):
        frame,_=h.prepare(self.raw);blocks,_=h.split_blocks(frame)
        dates=pd.to_datetime(frame.sold_date)
        self.assertLess(dates.iloc[blocks["training"]].max(),dates.iloc[blocks["selection"]].min())
        other=frame.drop(columns="sold_date");blocks,_=h.split_blocks(other)
        groups=other.latitude.round(1).astype(str)+":"+other.longitude.round(1).astype(str)
        for i,a in enumerate(blocks.values()):
            for b in list(blocks.values())[i+1:]:self.assertFalse(set(groups.iloc[a])&set(groups.iloc[b]))
    def test_preprocessing_learns_missing_value_and_scale_only_from_training(self):
        frame,_=h.prepare(self.raw);blocks,_=h.split_blocks(frame);train=blocks["training"]
        model=h.model_for("Ridge").fit(frame[h.FEATURES].iloc[train],frame.price.iloc[train])
        scaler=model.named_steps["columntransformer"].named_transformers_["numbers"].named_steps["standardscaler"]
        self.assertEqual(scaler.n_samples_seen_,len(train))
    def test_city_median_has_a_training_global_fallback(self):
        model=h.AreaMedian().fit(pd.DataFrame({"city":["A","A","B"]}),[1,3,8])
        np.testing.assert_allclose(model.predict(pd.DataFrame({"city":["A","missing"]})),[2,3])
if __name__=="__main__":unittest.main()

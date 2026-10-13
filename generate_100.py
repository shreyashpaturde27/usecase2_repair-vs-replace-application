"""Generates 100 test cases for the Repair-vs-Replace service (Appendix D rules).
Expected labels come from reference_decide(), a straight reading of the brief."""
import json, random, copy
random.seed(42)

LIFE = {"washing_machine":10,"refrigerator":12,"dishwasher":9,"oven_or_cooktop":13,
        "air_conditioner":10,"water_heater":8,"microwave":8}
CATS = list(LIFE)
FAULTS = ["no_power","not_heating","not_cooling","water_leak","drainage_or_blockage","noise_or_vibration",
          "door_seal_or_latch","control_panel_or_display","electrical_or_control_board","motor_or_drive",
          "installation_or_setup","other"]
SYMPTOM = {
 "no_power":["completely dead, no lights","does not switch on at all","no power since morning"],
 "not_heating":["not heating up, stays lukewarm","element seems dead, no heat","water never gets hot"],
 "not_cooling":["fridge warm for 3 days","not cooling, food spoiling","room stays hot, no cold air"],
 "water_leak":["water pooling on the floor","leaks from the bottom during cycle","dripping from the door"],
 "drainage_or_blockage":["water stays in the drum","not draining, standing water","drain seems blocked"],
 "noise_or_vibration":["loud banging noise while running","vibrates and walks across the floor","grinding noise"],
 "door_seal_or_latch":["door will not close properly","door latch broken, will not lock","seal torn and loose"],
 "control_panel_or_display":["display blank, buttons unresponsive","panel shows garbled characters","touch panel not responding"],
 "electrical_or_control_board":["trips randomly, board suspected","cycles restart by themselves","control board error code"],
 "motor_or_drive":["drum does not turn, motor hums","motor will not start","fan motor stuck"],
 "installation_or_setup":["not level after install","installed yesterday, will not start properly","setup problem after moving"],
 "other":["something is wrong, please check","intermittent problem, hard to describe","not working as before"],
}
SAFETY = ["I saw sparks from the back and it smells burnt","smoke coming out of the unit","strong gas smell near the cooktop",
          "got an electric shock when touching the door","small fire inside, I switched it off"]
# text that clearly describes a *different* fault than the structured field
CONTRA = {
 "not_cooling":"door will not close and the latch is broken",
 "water_leak":"completely dead, no lights, does not switch on",
 "motor_or_drive":"water pooling on the floor from the bottom",
 "door_seal_or_latch":"not cooling, food spoiling",
 "no_power":"loud banging noise and heavy vibration",
 "not_heating":"water leaking all over the floor",
 "control_panel_or_display":"drum does not turn, motor hums",
}
SAFETY_KW = ["spark","smoke","gas smell","smells of gas","electric shock","shock","fire"]

def cost(c):
    if c["labour_hours"] is None or any(p["price"] is None for p in c["parts"]): return None
    r=c["labour_rate_per_hour"]
    t=c["technician_travel_minutes"]
    if t is None: return None
    return round(sum(p["price"] for p in c["parts"])+c["labour_hours"]*r+(t/60)*r,2)

def reference_decide(c):
    txt=c["symptom_text"].lower()
    cst=cost(c); R=c["replacement_price"]; ratio=None if (cst is None or not R) else cst/R
    # ---- D5 escalations (win over everything)
    if c["prior_repairs_12m"]>=2 and c["customer_sentiment"]=="negative": return "escalate",cst,"D5 repeat+negative"
    if cst is None: return "escalate",cst,"D5 cost not computable"
    if any(k in txt for k in SAFETY_KW): return "escalate",cst,"D5 safety"
    if any(CONTRA.get(c["fault_category"],"@@")==txt for _ in [0]): return "escalate",cst,"D5 contradiction"
    # ---- warranty resolution
    w=c["warranty_status"]; age=c["product_age_months"]
    if w=="unknown":
        if age is None: return "escalate",cst,"D5 cannot resolve warranty"
        w="out_of_warranty" if age>24 else "in_warranty"
    life_m=LIFE[c["product_category"]]*12
    lead_over=any((p["lead_time_days"] or 0)>21 for p in c["parts"])
    trav=c["technician_travel_minutes"]
    # ---- replacement price null: only decide if it does not depend on it
    if R is None:
        if w in("in_warranty","extended") and lead_over: return "replace",cst,"D1b"
        if w=="out_of_warranty" and age is not None and age>0.7*life_m: return "replace",cst,"D2 age"
        return "escalate",cst,"D5 replacement price missing"
    # ---- D3
    if trav is not None and trav>120 and ratio>0.40: return "replace",cst,"D3"
    if w in("in_warranty","extended"):
        if lead_over: return "replace",cst,"D1b"
        return ("replace","D1a") [0:1] and (("replace",cst,"D1a") if ratio>0.60 else ("repair",cst,"D1a"))
    # out of warranty
    if age is None:
        return ("replace",cst,"D2 cost") if ratio>0.5 else ("escalate",cst,"D5 age missing")
    if ratio<=0.50 and age<=0.7*life_m: return "repair",cst,"D2"
    return "replace",cst,"D2"

def near_threshold(c):
    cst=cost(c); R=c["replacement_price"]
    if cst is None or not R: return False
    r=cst/R
    return any(abs(r-t)<=0.02 for t in (0.4,0.5,0.6))

def base(cat="washing_machine",warranty="out_of_warranty",age=30,R=40000,fault="motor_or_drive",
         lead=4,hours=1.5,rate=900,travel=40,prior=0,sent="neutral",sym=None,ratio=None):
    c={"case_id":"","product_category":cat,"product_age_months":age,"purchase_price":round(R*random.uniform(1.0,1.15)) if R else 40000,
       "replacement_price":R,"warranty_status":warranty,"fault_category":fault,
       "parts":[{"sku":f"{cat[:2].upper()}-{fault[:3].upper()}-{random.randint(100,999)}","description":"Replacement part",
                 "price":5000,"lead_time_days":lead}],
       "labour_hours":hours,"labour_rate_per_hour":rate,"technician_travel_minutes":travel,
       "prior_repairs_12m":prior,"customer_sentiment":sent,
       "symptom_text":sym or random.choice(SYMPTOM[fault])}
    if ratio is not None and R:   # tune part price so cost/R == ratio
        other=(hours or 0)*rate+((travel or 0)/60)*rate
        c["parts"][0]["price"]=round(ratio*R-other,2)
    return c

cases=[]  # (tag, case)
def add(tag,c): cases.append((tag,c))

# --- the 3 official examples
add("official_example",{"case_id":"","product_category":"washing_machine","product_age_months":30,"purchase_price":38000,"replacement_price":36000,
 "warranty_status":"out_of_warranty","fault_category":"motor_or_drive","parts":[{"sku":"WM-MTR-114","description":"Drive motor","price":6200,"lead_time_days":4}],
 "labour_hours":1.5,"labour_rate_per_hour":900,"technician_travel_minutes":40,"prior_repairs_12m":0,"customer_sentiment":"neutral","symptom_text":"drum does not turn, motor hums"})
add("official_example",{"case_id":"","product_category":"refrigerator","product_age_months":8,"purchase_price":52000,"replacement_price":49000,
 "warranty_status":"in_warranty","fault_category":"not_cooling","parts":[{"sku":"RF-CMP-220","description":"Compressor","price":14500,"lead_time_days":28}],
 "labour_hours":2.0,"labour_rate_per_hour":900,"technician_travel_minutes":25,"prior_repairs_12m":0,"customer_sentiment":"negative","symptom_text":"fridge warm for 3 days, food spoiled"})
add("official_example",{"case_id":"","product_category":"dishwasher","product_age_months":50,"purchase_price":41000,"replacement_price":None,
 "warranty_status":"extended","fault_category":"water_leak","parts":[{"sku":"DW-PMP-031","description":"Drain pump","price":None,"lead_time_days":6}],
 "labour_hours":1.0,"labour_rate_per_hour":900,"technician_travel_minutes":70,"prior_repairs_12m":2,"customer_sentiment":"negative","symptom_text":"third leak this year, I want this sorted or taken away"})

# --- boundary / edge cases (hand designed)
add("D2_ratio_exactly_50pct",base(ratio=0.50))
add("D2_ratio_51pct",base(ratio=0.51))
add("D2_ratio_49pct",base(ratio=0.49))
add("D2_age_exactly_70pct_of_life",base(cat="washing_machine",age=84,ratio=0.30))   # 84 = 0.7*120
add("D2_age_just_over_70pct",base(cat="washing_machine",age=85,ratio=0.30))
add("D2_age_just_under_70pct",base(cat="water_heater",age=67,ratio=0.30))          # 0.7*96=67.2
add("D2_age_over_life",base(cat="microwave",age=110,ratio=0.20))
add("D1a_ratio_exactly_60pct",base(warranty="in_warranty",age=10,ratio=0.60))
add("D1a_ratio_61pct",base(warranty="in_warranty",age=10,ratio=0.61))
add("D1a_ratio_59pct",base(warranty="extended",age=20,ratio=0.59))
add("D1a_cheap_repair_in_warranty",base(warranty="in_warranty",age=5,ratio=0.15))
add("D1b_lead_exactly_21",base(warranty="in_warranty",age=10,lead=21,ratio=0.30))
add("D1b_lead_22",base(warranty="in_warranty",age=10,lead=22,ratio=0.30))
add("D1b_extended_lead_30_cheap",base(warranty="extended",age=30,lead=30,ratio=0.10))
add("D1b_ignored_when_out_of_warranty",base(warranty="out_of_warranty",age=20,lead=35,ratio=0.30))
add("D3_travel_121_ratio_41",base(warranty="in_warranty",age=10,travel=121,ratio=0.41))
add("D3_travel_exactly_120_ratio_45",base(warranty="in_warranty",age=10,travel=120,ratio=0.45))
add("D3_travel_150_ratio_40_exact",base(warranty="in_warranty",age=10,travel=150,ratio=0.40))
add("D3_travel_150_ratio_30",base(warranty="in_warranty",age=10,travel=150,ratio=0.30))
add("D3_out_of_warranty_far_expensive",base(travel=180,age=20,ratio=0.45))
add("D4_unknown_age_24_is_in_warranty",base(warranty="unknown",age=24,ratio=0.55))
add("D4_unknown_age_25_is_out_of_warranty",base(warranty="unknown",age=25,ratio=0.55))
add("D4_unknown_young_repair",base(warranty="unknown",age=12,ratio=0.20))
add("D4_unknown_old_repair",base(warranty="unknown",age=60,ratio=0.30))
add("D4_unknown_age_null",base(warranty="unknown",age=None,ratio=0.30))
add("D5_repeat_negative",base(prior=2,sent="negative",ratio=0.20))
add("D5_three_repairs_negative",base(prior=3,sent="negative",ratio=0.20))
add("D5_repeat_but_neutral_is_not_escalate",base(prior=3,sent="neutral",ratio=0.20))
add("D5_negative_but_one_repair_not_escalate",base(prior=1,sent="negative",ratio=0.20))
add("D5_null_part_price",(lambda c:(c["parts"][0].update(price=None),c)[1])(base(ratio=0.2)))
add("D5_null_labour_hours",base(hours=None))
add("D5_null_price_beats_lead_time",(lambda c:(c["parts"][0].update(price=None),c)[1])(base(warranty="in_warranty",lead=40)))
add("D5_replacement_null_ratio_needed",base(R=None,warranty="out_of_warranty",age=20))
add("D5_replacement_null_but_lead_gt_21_replace",base(R=None,warranty="in_warranty",age=10,lead=30))
add("D5_replacement_null_old_unit_replace",base(R=None,warranty="out_of_warranty",age=110,cat="washing_machine"))
add("D5_safety_sparks",base(sym="I saw sparks from the back when I plugged it in",ratio=0.15,fault="no_power"))
add("D5_safety_smoke_in_warranty",base(warranty="in_warranty",age=6,sym="smoke coming out of the motor area",ratio=0.10))
add("D5_safety_gas",base(cat="oven_or_cooktop",fault="not_heating",sym="strong gas smell near the burner",ratio=0.20))
add("D5_safety_shock",base(sym="I got an electric shock touching the door",fault="door_seal_or_latch",ratio=0.2))
add("D5_contradiction_cooling_vs_door",base(cat="refrigerator",fault="not_cooling",sym=CONTRA["not_cooling"],ratio=0.2))
add("D5_contradiction_leak_vs_dead",base(fault="water_leak",sym=CONTRA["water_leak"],ratio=0.2))
add("D6_escalate_beats_D3",base(travel=200,ratio=0.6,prior=2,sent="negative"))
add("D6_escalate_beats_D1b",base(warranty="in_warranty",lead=40,prior=2,sent="negative",ratio=0.2))
add("D6_near_threshold_49_5",base(ratio=0.495))
add("D6_near_threshold_59_5_inwarranty",base(warranty="in_warranty",age=10,ratio=0.595))
add("empty_parts_list",(lambda c:(c.update(parts=[]),c)[1])(base()))
add("two_parts_sum",(lambda c:(c["parts"].append({"sku":"X-2","description":"Seal kit","price":1200,"lead_time_days":10}),c)[1])(base(ratio=0.30)))
add("two_parts_one_slow",(lambda c:(c["parts"].append({"sku":"X-3","description":"Board","price":3000,"lead_time_days":25}),c)[1])(base(warranty="extended",age=18,ratio=0.20)))
add("travel_null_cost_uncomputable?",base(travel=None))
add("zero_cost_labour",base(hours=0,travel=0,ratio=None))

# --- random cases to fill to 100
def rand_case():
    cat=random.choice(CATS); fault=random.choice(FAULTS)
    life_m=LIFE[cat]*12
    age=random.randint(1,int(life_m*1.3))
    w=random.choices(["in_warranty","extended","out_of_warranty","unknown"],[25,15,45,15])[0]
    R=random.choice([15000,22000,36000,49000,65000,80000])
    prior=random.choices([0,1,2,3],[60,20,12,8])[0]
    sent=random.choices(["negative","neutral","positive"],[30,45,25])[0]
    c=base(cat=cat,warranty=w,age=age,R=R,fault=fault,lead=random.choice([2,3,5,7,10,14,18,21,24,30,45]) if random.random()<0.9 else random.randint(1,14),
           hours=round(random.uniform(0.5,4),1),rate=random.choice([700,800,900,1000,1200]),
           travel=random.choice([10,20,35,45,60,90,110,125,150,180]),prior=prior,sent=sent,
           ratio=random.choice([0.08,0.15,0.25,0.35,0.45,0.55,0.65,0.8,1.0]))
    if random.random()<0.35:
        c["parts"].append({"sku":"EXTRA-1","description":"Minor part","price":random.choice([300,800,1500]),"lead_time_days":random.randint(1,12)})
    x=random.random()
    if x<0.05: c["parts"][0]["price"]=None
    elif x<0.08: c["labour_hours"]=None
    elif x<0.13: c["replacement_price"]=None
    elif x<0.17: c["symptom_text"]=random.choice(SAFETY)
    elif x<0.21 and fault in CONTRA: c["symptom_text"]=CONTRA[fault]
    elif x<0.24: c["product_age_months"]=None
    return c
while len(cases)<100:
    add("random",rand_case())
cases=cases[:100]

out=[]
for i,(tag,c) in enumerate(cases,1):
    c=copy.deepcopy(c); c["case_id"]=f"T-{i:03d}"
    d,cst,rule=reference_decide(c)
    out.append({"input":c,"expected":{"decision":d,"estimated_repair_cost":cst,"rule":rule,
                "low_confidence_expected":bool(c["warranty_status"]=="unknown" or near_threshold(c))},"tag":tag})
json.dump(out,open("test_cases_100.json","w"),indent=1)
json.dump([o["input"] for o in out],open("test_inputs_100.json","w"),indent=1)
from collections import Counter
print(Counter(o["expected"]["decision"] for o in out))

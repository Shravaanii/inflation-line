"""The turning points on the line: one short story per event, written in plain English.

Numbers come from MoSPI (inflation), RBI (repo rate) and NSE (Nifty). Context comes from
government press releases and news coverage of each event. Each story keeps to what is well
documented; where something is an estimate, it says so.
"""

EVENTS = [
    {
        "month": "2014-01", "name": "Where it begins", "short": "Inflation near 9%. The RBI changes its playbook.",
        "kicker": "January 2014", "headline": "Prices are running at almost 9%, and the RBI decides to aim at one number",
        "what": "India came into 2014 after years of high inflation; prices had been rising close to 10% a year. "
                "In January, a committee led by Urjit Patel advised the RBI to target consumer price inflation directly. "
                "The same month, the RBI raised the repo rate to 8%.",
        "why": "Food was the main problem. Vegetables, milk, eggs and pulses had become steadily dearer, and "
               "people had started to expect prices to keep rising, which made them rise more.",
        "numbers": [("Inflation", "8.6%"), ("Food inflation", "9.7%"), ("Repo rate", "8.00%"), ("RBI target, set in 2015", "4% ± 2")],
        "gained": "Savers. Fixed deposits paid around 9%, so money in the bank grew faster than prices.",
        "lost": "Borrowers and households living on fixed incomes, whose money bought less each month.",
        "rbi": "Raised the repo rate to 8% in January 2014. In February 2015 the government and the RBI signed an "
               "agreement to keep inflation at 4%, with a band from 2% to 6%.",
        "year": ["A new government came to power after the general election in May.",
                 "Jan Dhan accounts brought millions of families into banks.",
                 "World oil prices fell by about half in the second half of the year, which helped pull inflation down.",
                 "Mangalyaan reached Mars orbit in September."],
    },
    {
        "month": "2016-11", "name": "Demonetisation", "short": "Cash vanished overnight.",
        "kicker": "8 November 2016", "headline": "86% of the cash in circulation is cancelled in one evening",
        "what": "₹500 and ₹1,000 notes stopped being legal tender from midnight. Those notes were about 86% of all "
                "cash by value. People queued at banks for weeks to deposit and exchange them.",
        "why": "With cash short, people bought less, and farmers sold vegetables quickly at whatever price they "
               "could get. Food prices fell, and inflation went down instead of up.",
        "numbers": [("Inflation, Nov 2016", "3.6%"), ("Food inflation", "2.0%"), ("Lowest point, Jun 2017", "1.5%"),
                    ("Notes returned to banks", "99.3%")],
        "gained": "Digital payment apps and cards. Many people paid digitally for the first time.",
        "lost": "Daily-wage workers, small traders and farmers, who mostly used cash.",
        "rbi": "Kept the repo rate at 6.25% in December 2016, waiting to see the effect. The RBI's 2018 annual report "
               "said 99.3% of the cancelled notes came back to banks.",
        "year": ["Reliance Jio launched with free data and started a price war that made mobile data much cheaper.",
                 "Parliament passed the constitutional amendment for GST.",
                 "The new Monetary Policy Committee met for the first time in October.",
                 "UPI went live, the system that later took over everyday payments."],
    },
    {
        "month": "2017-07", "name": "GST", "short": "One tax for the whole country.",
        "kicker": "1 July 2017", "headline": "Goods and Services Tax replaces a maze of state and central taxes",
        "what": "GST replaced more than a dozen taxes, such as excise, service tax and state VAT, with one system "
                "of rates: 0%, 5%, 12%, 18% and 28%.",
        "why": "Some things became cheaper, like packaged food items that used to carry several taxes. Others "
               "became dearer, like phone bills and restaurant meals, as services went from 15% tax to 18%. "
               "Overall the effect on prices was small. Inflation had already fallen to a record low of 1.5% in June.",
        "numbers": [("Inflation, Jul 2017", "2.4%"), ("June 2017, a record low then", "1.5%"),
                    ("GST rates", "0/5/12/18/28%"), ("Repo rate after Aug cut", "6.00%")],
        "gained": "Businesses that sold across states, as goods moved more freely without checkposts.",
        "lost": "Small firms in the first months, which struggled with new filings and software.",
        "rbi": "Cut the repo rate to 6% in August 2017, as inflation was well below target.",
        "year": ["The Supreme Court declared privacy a fundamental right.",
                 "RERA started protecting home buyers from delayed projects.",
                 "Several states announced farm loan waivers."],
    },
    {
        "month": "2019-12", "name": "Onion crisis", "short": "Onions cross ₹100 a kg.",
        "kicker": "December 2019", "headline": "Onions cost more than ₹100 a kilo and inflation jumps above 7%",
        "what": "Late and very heavy rains damaged the onion crop. Retail onion prices went above ₹100 a kilo in many "
                "cities. The government banned onion exports in September and imported onions to add supply.",
        "why": "Onions are in almost every Indian meal, so there is nothing to switch to. A small shortage "
               "pushes the price up a lot, and vegetable inflation rose to 60%.",
        "numbers": [("Inflation", "7.4%"), ("Food inflation", "14.2%"), ("Vegetable inflation", "60.5%"),
                    ("Repo rate", "5.15%")],
        "gained": "Farmers whose onion crop survived, and traders holding stock.",
        "lost": "Every kitchen, and restaurants and street-food sellers whose costs jumped.",
        "rbi": "Had cut rates five times in 2019 to support slowing growth. In December it surprised markets by "
               "pausing, because of the onion-led jump in inflation.",
        "year": ["The government cut the corporate tax rate to 22% to revive investment.",
                 "Economic growth slowed to its weakest pace in about six years.",
                 "The PMC Bank crisis froze depositors' money."],
    },
    {
        "month": "2020-04", "name": "Lockdown", "short": "Prices estimated, not collected.",
        "kicker": "25 March 2020", "headline": "India shuts down to fight Covid-19, and even the price collectors stay home",
        "what": "A nationwide lockdown stopped shops, transport and factories. MoSPI's staff could not collect "
                "prices in many markets, so the April and May 2020 numbers were partly estimated.",
        "why": "Two opposite forces. People bought less, which pulled some prices down. But supply chains broke, "
               "so food that did reach markets cost more. Petrol and diesel taxes were also raised in May.",
        "numbers": [("Inflation (estimated)", "7.2%"), ("Food inflation", "11.7%"), ("Repo rate, May 2020", "4.00%"),
                    ("GDP fall, Apr–Jun 2020", "about 24%")],
        "gained": "Online grocery and delivery apps, and anyone with a stable salary and savings.",
        "lost": "Migrant workers, small businesses and the self-employed, who lost income overnight.",
        "rbi": "Cut the repo rate to 4.4% in March and to a record low of 4% in May. It also let borrowers pause "
               "loan EMIs for six months.",
        "year": ["Migrant workers walked hundreds of kilometres home.",
                 "Free food grains were given to about 80 crore people.",
                 "The government announced a ₹20 lakh crore relief package."],
    },
    {
        "month": "2022-04", "name": "War & fuel", "short": "Highest inflation in eight years.",
        "kicker": "February – April 2022", "headline": "War in Ukraine sends oil and cooking oil prices soaring",
        "what": "Russia invaded Ukraine in February 2022. Crude oil went above $130 a barrel in March. India raised "
                "petrol and diesel prices by about ₹10 a litre within weeks, and sunflower oil, which mostly came "
                "from Ukraine, became scarce.",
        "why": "Fuel makes everything cost more to move, and edible oil is used in every kitchen. Oils and fats "
               "inflation went to 17% and inflation stayed above 6% for most of the year.",
        "numbers": [("Inflation", "7.8%"), ("Oils and fats inflation", "17.3%"), ("Repo rate by Feb 2023", "6.50%"),
                    ("Total RBI hikes", "2.5 points")],
        "gained": "Oil producers and companies selling commodities.",
        "lost": "Households with loans, as EMIs went up with every rate hike.",
        "rbi": "Made a surprise hike in May 2022, between scheduled meetings, then kept raising rates until "
               "February 2023, from 4% to 6.5%. In November 2022 it wrote to the government explaining why it had "
               "missed its target, the first time it had to do that.",
        "year": ["India banned wheat exports in May after a heatwave hurt the crop.",
                 "The government cut excise duty on petrol and diesel.",
                 "The rupee crossed 80 to the dollar for the first time.",
                 "5G mobile service launched in October."],
    },
    {
        "month": "2023-07", "name": "Tomato summer", "short": "Vegetables +37% in a year.",
        "kicker": "July 2023", "headline": "Tomatoes cost ₹200 a kilo and McDonald's takes them off the menu",
        "what": "A heatwave, then heavy rains and crop disease cut tomato supply. Retail prices reached about ₹200 a "
                "kilo in many cities. The government sold subsidised tomatoes through NAFED and NCCF vans.",
        "why": "Tomatoes cannot be stored for long, so a supply cut shows up in prices within days. Vegetable "
               "inflation rose to 37% and pulled overall inflation to a 15-month high.",
        "numbers": [("Inflation", "7.4%"), ("Food inflation", "11.5%"), ("Vegetable inflation", "37.4%"),
                    ("LPG cut, Aug 2023", "₹200")],
        "gained": "Tomato farmers lucky enough to have a harvest. Some made record money in a few weeks.",
        "lost": "Households, restaurants and fast-food chains.",
        "rbi": "Held the repo rate at 6.5%, calling the spike temporary, which it was. Inflation was back near 5% "
               "by September.",
        "year": ["Chandrayaan-3 landed near the Moon's south pole in August.",
                 "India banned exports of non-basmati white rice.",
                 "The ₹2,000 note was withdrawn.",
                 "India hosted the G20 summit in New Delhi."],
    },
    {
        "month": "2024-10", "name": "Vegetable spike", "short": "Above 6% for the first time in a year.",
        "kicker": "October 2024", "headline": "Late rains and dearer cooking oil push inflation past 6%",
        "what": "The monsoon withdrew late and damaged crops. Vegetable prices were 42% higher than a year earlier. "
                "In September the government had also raised import duty on edible oils, and world prices were rising.",
        "why": "Food was almost the whole story. Food inflation hit 10.9%, while the rest of the basket stayed calm.",
        "numbers": [("Inflation", "6.2%"), ("Food inflation", "10.9%"), ("Vegetable inflation", "42.2%"),
                    ("Oils and fats inflation", "9.5%")],
        "gained": "Edible oil producers at home, protected by the higher duty.",
        "lost": "Poorer households, who spend more of their income on food.",
        "rbi": "Kept the repo rate at 6.5% all year. In December, Sanjay Malhotra became the new Governor.",
        "year": ["The general election returned the government with a coalition.",
                 "The Nifty hit a record in September, then foreign investors sold heavily in October.",
                 "Gold prices kept setting records."],
    },
    {
        "month": "2025-10", "name": "Record low", "short": "Inflation falls to 0.25%.",
        "kicker": "October 2025", "headline": "GST cuts and cheap food take inflation to its lowest ever",
        "what": "From 22 September 2025, GST was simplified to two main rates, 5% and 18%, with 40% for luxury and "
                "'sin' goods. Many everyday items, from soap and ghee to small cars and ACs, got cheaper. At the "
                "same time, a good harvest made food cheaper than a year before.",
        "why": "Food prices were falling (food inflation was -5%), and the tax cut lowered prices across the basket. "
               "Gold was the big exception: gold jewellery was up more than 50% in a year.",
        "numbers": [("Inflation", "0.25%"), ("Food inflation", "-5.0%"), ("New GST rates", "5% / 18%"),
                    ("Repo rate, Dec 2025", "5.25%")],
        "gained": "Shoppers, and companies selling cars, appliances and packaged goods, which saw a festive-season rush.",
        "lost": "Farmers, whose crop prices fell below last year's.",
        "rbi": "Cut the repo rate by a full 1 point in the first half of 2025, and once more in December to 5.25%.",
        "year": ["The US raised tariffs on many Indian goods to 50%.",
                 "Income up to ₹12 lakh became tax-free under the new tax regime.",
                 "Gold crossed $4,000 an ounce."],
    },
    {
        "month": "2026-02", "name": "New basket", "short": "India measures inflation a new way.",
        "kicker": "12 February 2026", "headline": "A new CPI: base year 2024, a new basket and online prices",
        "what": "MoSPI replaced the 2012 CPI with a new series based on 2024. The basket now includes things like "
                "streaming plans, airfares and prices from e-commerce sites, grouped into 12 international categories.",
        "why": "Families now spend a smaller share on food than they did in 2012. Food and beverages went from about "
               "46% of the basket to about 37%. This page uses the old series up to December 2025 and the new one from "
               "January 2026.",
        "numbers": [("Inflation, Feb 2026", "3.2%"), ("First reading, Jan 2026", "2.7%"), ("Food's share now", "36.8%"),
                    ("Divisions in the basket", "12")],
        "gained": "Anyone using the numbers. The index now looks more like what people really buy.",
        "lost": "Simple comparisons with old figures, which need care across the change.",
        "rbi": "Kept the repo rate at 5.25%. In April the government kept the inflation target at 4% (band 2–6%) "
               "for another five years, to March 2031.",
        "year": ["War involving Iran began in February and disrupted shipping through the Strait of Hormuz.",
                 "A new GDP series with base year 2022-23 was released.",
                 "The Nifty had its worst start to a year in a decade."],
    },
    {
        "month": "LATEST", "name": "Above six again", "short": "Weak monsoon, costly oil, rate hikes.",
        "kicker": "October – November 2026", "headline": "Inflation crosses 6% and the RBI raises rates twice",
        "what": "Inflation rose every month in 2026, from 2.7% in January to 6.2% in November. India raised petrol "
                "and diesel prices in May for the first time in four years, after the Iran war pushed crude oil "
                "sharply higher. Then a weak monsoon, about 13% below normal, hurt crops.",
        "why": "Food did most of the work. Onions cost more than twice as much as a year earlier, and garlic, ginger, "
               "lemon and sugar were all up sharply. Restaurant meals rose 10%. Last year's very low prices also "
               "make this year's rise look bigger, which economists call a base effect.",
        "numbers": [("Inflation, Nov 2026", "6.17%"), ("Food inflation", "9.0%"), ("Onion, a year on", "+118%"),
                    ("Repo rate, Dec 2026", "6.00%")],
        "gained": "Savers, as deposit rates start to rise again, and farmers with crops to sell.",
        "lost": "Borrowers, whose EMIs rise with every hike, and households whose food bill jumped.",
        "rbi": "Raised the repo rate from 5.25% to 5.5% in October, its first hike since 2023, then by a bigger "
               "0.5 point to 6% on 4 December.",
        "year": ["The Nifty fell about 13% by September as foreign investors sold heavily, then recovered most of it "
                 "by December.",
                 "The government allowed duty-free sugar imports to cool prices.",
                 "IT stocks had their worst year in a long time."],
    },
]


def event_rows():
    """Flat rows for the database (Ask can search them)."""
    rows = []
    for e in EVENTS:
        rows.append({"month": e["month"], "name": e["name"], "headline": e["headline"], "what": e["what"],
                     "why": e["why"], "rbi": e["rbi"], "gained": e["gained"], "lost": e["lost"],
                     "numbers": "; ".join(f"{k}: {v}" for k, v in e["numbers"]),
                     "year_headlines": " | ".join(e["year"])})
    return rows

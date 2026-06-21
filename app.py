import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from faker import Faker
from datetime import datetime, timedelta
import uuid
from pathlib import Path
import os


st.set_page_config(page_title="PlaceMux Job Supply Analytics", layout="wide")
fake = Faker()


def uid(prefix=""):
    return f"{prefix}{uuid.uuid4().hex[:8]}"


DATA_DIR = Path(__file__).resolve().parent / "data"


def save_seed_csvs(jobs_df, candidates_df, events_df):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    jobs_df.to_csv(DATA_DIR / "jobs.csv", index=False)
    candidates_df.to_csv(DATA_DIR / "candidates.csv", index=False)
    events_df.to_csv(DATA_DIR / "event_logs.csv", index=False)


def save_marketplace_csvs(listings_df, users_df, bookings_df):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    listings_df.to_csv(DATA_DIR / "listings.csv", index=False)
    users_df.to_csv(DATA_DIR / "users.csv", index=False)
    bookings_df.to_csv(DATA_DIR / "bookings.csv", index=False)


def load_marketplace_csvs():
    listings_file = DATA_DIR / "listings.csv"
    users_file = DATA_DIR / "users.csv"
    bookings_file = DATA_DIR / "bookings.csv"
    if listings_file.exists() and users_file.exists() and bookings_file.exists():
        listings = pd.read_csv(listings_file, parse_dates=["posted_at"]) 
        users = pd.read_csv(users_file, parse_dates=["signup_date"]) 
        bookings = pd.read_csv(bookings_file, parse_dates=["booked_at"]) 
        return listings, users, bookings
    return None


def load_seed_csvs():
    jobs_file = DATA_DIR / "jobs.csv"
    cand_file = DATA_DIR / "candidates.csv"
    events_file = DATA_DIR / "event_logs.csv"
    if jobs_file.exists() and cand_file.exists() and events_file.exists():
        jobs = pd.read_csv(jobs_file, parse_dates=["posted_at"]) 
        candidates = pd.read_csv(cand_file)
        events = pd.read_csv(events_file, parse_dates=["timestamp"]) 
        return jobs, candidates, events
    return None


def init_session():
    if "jobs_df" not in st.session_state:
        loaded = load_seed_csvs()
        if loaded is not None:
            jobs, candidates, events = loaded
            st.session_state.jobs_df = jobs
            st.session_state.candidates_df = candidates
            st.session_state.events_df = events
        else:
            jobs, candidates, events = generate_seed_data()
            st.session_state.jobs_df = jobs
            st.session_state.candidates_df = candidates
            st.session_state.events_df = events
            # persist initial data
            try:
                save_seed_csvs(jobs, candidates, events)
            except Exception:
                pass

    # load marketplace CSVs if present
    if "listings_df" not in st.session_state:
        mp = load_marketplace_csvs()
        if mp is not None:
            listings, users, bookings = mp
            st.session_state.listings_df = listings
            st.session_state.users_df = users
            st.session_state.bookings_df = bookings
        else:
            # initialize empty dataframes if not present
            st.session_state.listings_df = pd.DataFrame(columns=["listing_id","title","seller_id","category","price","location","posted_at","active"]) 
            st.session_state.users_df = pd.DataFrame(columns=["user_id","name","role","location","signup_date"]) 
            st.session_state.bookings_df = pd.DataFrame(columns=["booking_id","listing_id","buyer_id","price","booked_at"]) 


def generate_seed_data(n_jobs=25, n_candidates=200, days_span=90):
    skills = [
        "Python",
        "SQL",
        "Data Analysis",
        "JavaScript",
        "Machine Learning",
        "DevOps",
        "React",
        "Project Management",
    ]
    companies = [fake.company() for _ in range(12)]
    locations = [fake.city() for _ in range(12)]

    # Jobs
    jobs = []
    for i in range(n_jobs):
        posted_at = datetime.now() - timedelta(days=int(np.random.rand() * days_span))
        skill = np.random.choice(skills)
        skill_threshold = int(np.clip(np.random.normal(60, 12), 40, 90))
        jobs.append(
            {
                "job_id": uid("job-"),
                "title": fake.job(),
                "company": np.random.choice(companies),
                "skill": skill,
                "skill_threshold": skill_threshold,
                "salary": int(np.random.randint(40000, 180000)),
                "location": np.random.choice(locations),
                "posted_at": posted_at.date(),
            }
        )

    jobs_df = pd.DataFrame(jobs)

    # Candidates
    candidates = []
    for i in range(n_candidates):
        skill = np.random.choice(skills)
        score = int(np.clip(np.random.normal(65, 18), 0, 100))
        candidates.append(
            {
                "candidate_id": uid("cand-"),
                "name": fake.name(),
                "primary_skill": skill,
                "skill_score": score,
                "location": np.random.choice(locations),
            }
        )
    candidates_df = pd.DataFrame(candidates)

    # Events
    events = []
    # initial job_posted events
    for _, r in jobs_df.iterrows():
        events.append(
            {
                "event_id": uid("evt-"),
                "event_type": "job_posted",
                "job_id": r.job_id,
                "candidate_id": None,
                "timestamp": datetime.combine(r.posted_at, datetime.min.time()),
            }
        )

    # Some random views and applications
    for _ in range(int(n_candidates * 0.6)):
        job = jobs_df.sample(1).iloc[0]
        cand = candidates_df.sample(1).iloc[0]
        t = datetime.now() - timedelta(days=int(np.random.rand() * days_span))
        events.append(
            {
                "event_id": uid("evt-"),
                "event_type": "job_viewed",
                "job_id": job.job_id,
                "candidate_id": cand.candidate_id,
                "timestamp": t,
            }
        )
        # chance to apply
        if np.random.rand() < 0.35:
            events.append(
                {
                    "event_id": uid("evt-"),
                    "event_type": "job_applied",
                    "job_id": job.job_id,
                    "candidate_id": cand.candidate_id,
                    "timestamp": t + timedelta(minutes=5),
                }
            )
            # check threshold
            job_threshold = job.skill_threshold
            cand_score = cand.skill_score
            events.append(
                {
                    "event_id": uid("evt-"),
                    "event_type": "skill_threshold_passed" if cand_score >= job_threshold else "skill_threshold_failed",
                    "job_id": job.job_id,
                    "candidate_id": cand.candidate_id,
                    "timestamp": t + timedelta(minutes=6),
                }
            )

    events_df = pd.DataFrame(events)

    return jobs_df, candidates_df, events_df


def log_event(event_type, job_id, candidate_id=None):
    e = {
        "event_id": uid("evt-"),
        "event_type": event_type,
        "job_id": job_id,
        "candidate_id": candidate_id,
        "timestamp": datetime.now(),
    }
    st.session_state.events_df = pd.concat([st.session_state.events_df, pd.DataFrame([e])], ignore_index=True)
    # persist events
    try:
        save_seed_csvs(st.session_state.jobs_df, st.session_state.candidates_df, st.session_state.events_df)
    except Exception:
        pass


def post_job_form():
    st.sidebar.header("Post a Job")
    with st.sidebar.form("post_job"):
        title = st.text_input("Job Title")
        company = st.text_input("Company")
        skill = st.selectbox("Skill", sorted(st.session_state.candidates_df.primary_skill.unique()))
        threshold = st.slider("Skill Threshold", 0, 100, 60)
        salary = st.number_input("Salary", min_value=20000, max_value=500000, value=60000, step=1000)
        location = st.text_input("Location")
        submitted = st.form_submit_button("Post Job")
        if submitted:
            new_job = {
                "job_id": uid("job-"),
                "title": title or fake.job(),
                "company": company or fake.company(),
                "skill": skill,
                "skill_threshold": threshold,
                "salary": int(salary),
                "location": location or fake.city(),
                "posted_at": datetime.now().date(),
            }
            st.session_state.jobs_df = pd.concat([st.session_state.jobs_df, pd.DataFrame([new_job])], ignore_index=True)
            log_event("job_posted", new_job["job_id"])
            st.success("Job posted")


def apply_candidate_to_job(job_id, candidate_id):
    # record application and validation
    log_event("job_applied", job_id, candidate_id)
    job = st.session_state.jobs_df[st.session_state.jobs_df.job_id == job_id].iloc[0]
    cand = st.session_state.candidates_df[st.session_state.candidates_df.candidate_id == candidate_id].iloc[0]
    if cand.skill_score >= job.skill_threshold:
        log_event("skill_threshold_passed", job_id, candidate_id)
        return True
    else:
        log_event("skill_threshold_failed", job_id, candidate_id)
        return False


def compute_metrics(filtered_jobs, events):
    total_jobs = len(filtered_jobs)
    # Active jobs: posted within last 30 days
    if total_jobs > 0:
        active_jobs = (pd.to_datetime(filtered_jobs.posted_at) >= (pd.Timestamp.now() - pd.Timedelta(days=30))).sum()
    else:
        active_jobs = 0

    # Applications per job
    apps = events[events.event_type == "job_applied"].groupby("job_id").size()
    avg_apps_per_job = float(apps.mean()) if len(apps) > 0 else 0.0

    # Skill pass/fail
    pass_count = (events.event_type == "skill_threshold_passed").sum()
    fail_count = (events.event_type == "skill_threshold_failed").sum()
    total_validations = pass_count + fail_count
    pass_rate = (pass_count / total_validations) * 100 if total_validations > 0 else 0.0
    fail_rate = (fail_count / total_validations) * 100 if total_validations > 0 else 0.0

    # Job supply growth: cumulative jobs by posted_at
    if not filtered_jobs.empty:
        growth = (
            filtered_jobs.assign(posted_at=pd.to_datetime(filtered_jobs.posted_at)).sort_values("posted_at").groupby("posted_at").size().cumsum().reset_index(name="cumulative_jobs")
        )
    else:
        growth = pd.DataFrame({"posted_at": [], "cumulative_jobs": []})

    return {
        "total_jobs": total_jobs,
        "active_jobs": int(active_jobs),
        "avg_apps_per_job": round(avg_apps_per_job, 2),
        "pass_rate": round(pass_rate, 1),
        "fail_rate": round(fail_rate, 1),
        "growth": growth,
    }


def charts_and_kpis(filtered_jobs, filtered_candidates, filtered_events, filters):
    metrics = compute_metrics(filtered_jobs, filtered_events)

    # KPI cards
    k1, k2, k3, k4, k5 = st.columns([1.2, 1, 1, 1, 1])
    k1.metric("Total Jobs Posted", metrics["total_jobs"]) 
    k2.metric("Active Jobs (30d)", metrics["active_jobs"]) 
    k3.metric("Avg Applications/Job", metrics["avg_apps_per_job"]) 
    k4.metric("Skill Pass Rate", f"{metrics['pass_rate']}%")
    k5.metric("Skill Fail Rate", f"{metrics['fail_rate']}%")

    st.markdown("---")

    # Job supply growth
    growth = metrics["growth"]
    if not growth.empty:
        fig_growth = px.line(growth, x="posted_at", y="cumulative_jobs", title="Job Supply Growth (cumulative)")
        st.plotly_chart(fig_growth, use_container_width=True)

    # Applications per job (top 10)
    apps = filtered_events[filtered_events.event_type == "job_applied"].groupby("job_id").size().reset_index(name="applications")
    apps = apps.merge(filtered_jobs[["job_id", "title", "company"]], on="job_id", how="left")
    if not apps.empty:
        apps_sorted = apps.sort_values("applications", ascending=False).head(12)
        fig_apps = px.bar(apps_sorted, x="applications", y="title", orientation="h", color="company", title="Applications per Job (top)")
        st.plotly_chart(fig_apps, use_container_width=True)

    # Skill pass/fail pie
    pf = filtered_events[filtered_events.event_type.isin(["skill_threshold_passed", "skill_threshold_failed"])].groupby("event_type").size().reset_index(name="count")
    if not pf.empty:
        fig_pf = px.pie(pf, values="count", names="event_type", title="Skill Threshold Pass vs Fail")
        st.plotly_chart(fig_pf, use_container_width=True)

    # Jobs by location
    jb = filtered_jobs.groupby("location").size().reset_index(name="count").sort_values("count", ascending=False).head(12)
    if not jb.empty:
        fig_loc = px.bar(jb, x="location", y="count", title="Jobs by Location")
        st.plotly_chart(fig_loc, use_container_width=True)

    # Table of jobs
    st.markdown("### Jobs table")
    st.dataframe(filtered_jobs.sort_values("posted_at", ascending=False).reset_index(drop=True))


def sidebar_filters():
    st.sidebar.header("Filters")
    skill_opts = sorted(st.session_state.jobs_df.skill.unique())
    loc_opts = sorted(st.session_state.jobs_df.location.unique())
    comp_opts = sorted(st.session_state.jobs_df.company.unique())

    skills = st.sidebar.multiselect("Skill", options=skill_opts, default=skill_opts)
    locations = st.sidebar.multiselect("Location", options=loc_opts, default=loc_opts)
    companies = st.sidebar.multiselect("Company", options=comp_opts, default=comp_opts)

    return {"skills": skills, "locations": locations, "companies": companies}


def apply_filters(filters):
    jd = st.session_state.jobs_df.copy()
    cd = st.session_state.candidates_df.copy()
    ed = st.session_state.events_df.copy()

    if filters["skills"]:
        jd = jd[jd.skill.isin(filters["skills"])].copy()
        ed = ed[ed.job_id.isin(jd.job_id)]

    if filters["locations"]:
        jd = jd[jd.location.isin(filters["locations"])].copy()
        ed = ed[ed.job_id.isin(jd.job_id)]

    if filters["companies"]:
        jd = jd[jd.company.isin(filters["companies"])].copy()
        ed = ed[ed.job_id.isin(jd.job_id)]

    return jd, cd, ed


def job_list_and_actions(filtered_jobs, filtered_candidates):
    st.sidebar.markdown("---")
    st.sidebar.header("Inspect Jobs & Apply")
    job_choice = st.sidebar.selectbox("Choose job", options=filtered_jobs.job_id.tolist() if not filtered_jobs.empty else [])
    if job_choice:
        job = filtered_jobs[filtered_jobs.job_id == job_choice].iloc[0]
        st.sidebar.write(f"**{job.title}** @ {job.company}")
        st.sidebar.write(f"Skill: {job.skill} (threshold {job.skill_threshold})")
        st.sidebar.write(f"Location: {job.location}")
        if st.sidebar.button("View Job"):
            log_event("job_viewed", job_choice)
            st.sidebar.success("View logged")

        st.sidebar.markdown("### Apply as candidate")
        cands_for_skill = filtered_candidates[filtered_candidates.primary_skill == job.skill]
        cand_choice = st.sidebar.selectbox("Candidate", options=cands_for_skill.candidate_id.tolist() if not cands_for_skill.empty else [])
        if cand_choice and st.sidebar.button("Apply"):
            passed = apply_candidate_to_job(job_choice, cand_choice)
            if passed:
                st.sidebar.success("Candidate passed the skill threshold")
            else:
                st.sidebar.error("Candidate failed the skill threshold")


def show_marketplace_liquidity():
    listings = st.session_state.listings_df.copy()
    users = st.session_state.users_df.copy()
    bookings = st.session_state.bookings_df.copy()
    events = st.session_state.events_df.copy()
    jobs = st.session_state.jobs_df.copy() if "jobs_df" in st.session_state else pd.DataFrame()
    # Forms: create listing and create booking
    with st.expander("Create New Listing"):
        with st.form("create_listing_form"):
            l_title = st.text_input("Listing Title")
            l_category = st.text_input("Category")
            l_price = st.number_input("Price", min_value=0.0, value=100.0, step=1.0)
            l_seller = st.selectbox("Seller ID", options=users[users.role == "seller"].user_id.tolist() if not users.empty else [])
            submit_l = st.form_submit_button("Create Listing")
            if submit_l:
                # Validation: price must be non-negative
                if float(l_price) < 0:
                    st.error("Price cannot be negative. Listing not created.")
                    # log validation failure
                    temp_id = uid("list-")
                    log_event("validation_failed", temp_id, candidate_id="negative_price")
                else:
                    new_listing = {
                        "listing_id": uid("list-"),
                        "title": l_title or "Untitled",
                        "seller_id": l_seller or None,
                        "category": l_category or "General",
                        "price": float(l_price),
                        "location": users[users.user_id == l_seller].location.values[0] if (not users.empty and l_seller in users.user_id.values) else "",
                        "posted_at": datetime.now().date(),
                        "active": True,
                    }
                    st.session_state.listings_df = pd.concat([st.session_state.listings_df, pd.DataFrame([new_listing])], ignore_index=True)
                    # persist
                    try:
                        save_marketplace_csvs(st.session_state.listings_df, st.session_state.users_df, st.session_state.bookings_df)
                    except Exception:
                        pass
                    # log event
                    log_event("listing_created", new_listing["listing_id"], candidate_id=None)
                    st.success("Listing created")

    with st.expander("Create Booking"):
        with st.form("create_booking_form"):
            b_buyer = st.selectbox("Buyer ID", options=users[users.role == "buyer"].user_id.tolist() if not users.empty else [])
            b_listing = st.selectbox("Listing ID", options=listings.listing_id.tolist() if not listings.empty else [])
            b_amount = st.number_input("Booking Amount", min_value=0.0, value=0.0, step=1.0)
            submit_b = st.form_submit_button("Create Booking")
            if submit_b:
                # Basic validation flow using a flag
                valid = True
                if not b_listing or not b_buyer:
                    st.error("Select a buyer and a listing")
                    log_event("validation_failed", b_listing or "", candidate_id="missing_buyer_or_listing")
                    valid = False

                if valid:
                    # validate buyer exists and is a buyer
                    valid_buyer = (not users.empty) and (b_buyer in users.user_id.values) and (users[users.user_id == b_buyer].role.values[0] == "buyer")
                    if not valid_buyer:
                        st.error("Invalid buyer ID. Booking not created.")
                        log_event("validation_failed", b_listing, candidate_id="invalid_buyer")
                        valid = False

                if valid:
                    # validate listing exists
                    if listings.empty or b_listing not in listings.listing_id.values:
                        st.error("Invalid listing ID. Booking not created.")
                        log_event("validation_failed", b_listing, candidate_id="invalid_listing")
                        valid = False

                if valid:
                    # validate listing active
                    listing_row = listings[listings.listing_id == b_listing].iloc[0]
                    active_val = listing_row.get("active", True)
                    is_active = False
                    if isinstance(active_val, bool):
                        is_active = active_val
                    else:
                        try:
                            is_active = str(active_val).lower() in ("true", "1", "t")
                        except Exception:
                            is_active = False
                    if not is_active:
                        st.error("Cannot book an inactive listing.")
                        log_event("validation_failed", b_listing, candidate_id="inactive_listing")
                        valid = False

                if valid:
                    # determine price
                    try:
                        price_val = float(b_amount) if b_amount > 0 else float(listings[listings.listing_id == b_listing].price.values[0])
                    except Exception:
                        st.error("Invalid booking amount")
                        log_event("validation_failed", b_listing, candidate_id="invalid_amount")
                        valid = False

                if valid:
                    # ensure unique booking id
                    new_bid = uid("bk-")
                    existing_bids = set(st.session_state.bookings_df.booking_id.astype(str).tolist()) if not st.session_state.bookings_df.empty else set()
                    attempts = 0
                    while new_bid in existing_bids and attempts < 5:
                        new_bid = uid("bk-")
                        attempts += 1
                    if new_bid in existing_bids:
                        st.error("Could not generate unique booking id. Try again.")
                        log_event("validation_failed", b_listing, candidate_id="booking_id_collision")
                        valid = False

                if valid:
                    new_booking = {
                        "booking_id": new_bid,
                        "listing_id": b_listing,
                        "buyer_id": b_buyer,
                        "price": float(price_val),
                        "booked_at": datetime.now(),
                    }
                    st.session_state.bookings_df = pd.concat([st.session_state.bookings_df, pd.DataFrame([new_booking])], ignore_index=True)
                    # persist marketplace csvs
                    try:
                        save_marketplace_csvs(st.session_state.listings_df, st.session_state.users_df, st.session_state.bookings_df)
                    except Exception:
                        pass
                    # log booking events
                    log_event("booking_initiated", new_booking["listing_id"], candidate_id=b_buyer)
                    # immediate completion
                    log_event("booking_completed", new_booking["listing_id"], candidate_id=b_buyer)
                    st.success("Booking created and recorded")

        # Basic KPIs
        total_listings = len(listings)
        active_listings = (pd.to_datetime(listings.posted_at) >= (pd.Timestamp.now() - pd.Timedelta(days=30))).sum() if total_listings>0 else 0
        total_views = 0
        # listing views stored in events with event_type 'listing_view' and job_id used for listing_id
        if not events.empty:
            total_views = events[events.event_type == "listing_view"].shape[0]
        total_bookings = len(bookings)
        unique_buyers = bookings.buyer_id.nunique() if not bookings.empty else 0
        unique_sellers = listings.seller_id.nunique() if not listings.empty else 0

        app_per_listing = round(total_bookings / total_listings, 2) if total_listings else 0
        demand_conversion = round((total_bookings / total_views) * 100, 1) if total_views else None

        # Listing fill rate = listings with >=1 booking / total listings
        filled_listings = bookings.listing_id.nunique() if not bookings.empty else 0
        listing_fill_rate = round((filled_listings / total_listings) * 100, 1) if total_listings else 0

        # Buyer to seller ratio
        b2s = round(unique_buyers / unique_sellers, 2) if unique_sellers else None

        # GMV
        gmv = bookings.price.sum() if not bookings.empty else 0

        # Time to match: average days between listing.posted_at and booking.booked_at (per booking)
        time_to_match = None
        if not bookings.empty and not listings.empty:
            merged = bookings.merge(listings[["listing_id","posted_at"]], left_on="listing_id", right_on="listing_id", how="left")
            merged["posted_at"] = pd.to_datetime(merged.posted_at)
            merged["booked_at"] = pd.to_datetime(merged.booked_at)
            merged["ttm_days"] = (merged.booked_at - merged.posted_at).dt.total_seconds() / 86400.0
            time_to_match = round(merged.ttm_days.mean(), 2)

        # Supply activation rate: sellers with >=1 booking / total sellers
        sellers_with_bookings = listings[listings.listing_id.isin(bookings.listing_id)].seller_id.nunique() if not bookings.empty else 0
        supply_activation = round((sellers_with_bookings / unique_sellers) * 100, 1) if unique_sellers else None

        # Repeat transaction rate: buyers with >1 booking / total buyers
        repeat_rate = None
        if not bookings.empty:
            buyer_counts = bookings.groupby("buyer_id").size()
            repeat_buyers = (buyer_counts > 1).sum()
            repeat_rate = round((repeat_buyers / unique_buyers) * 100, 1) if unique_buyers else 0

        c1, c2, c3, c4, c5, c6 = st.columns([1,1,1,1,1,1])
        c1.metric("Total Listings", int(total_listings))
        c2.metric("Active Listings (30d)", int(active_listings))
        c3.metric("Listing Fill Rate", f"{listing_fill_rate}%")
        c4.metric("Buyer to Seller Ratio", b2s if b2s is not None else "N/A")
        c5.metric("GMV", f"${int(gmv):,}")
        c6.metric("Time To Match (days)", time_to_match if time_to_match is not None else "N/A")

        st.markdown("---")

        # Demand conversion
        if demand_conversion is not None:
            st.metric("Demand Conversion Rate", f"{demand_conversion}%")
        else:
            st.write("Demand Conversion Rate: no listing view events present")

        # Supply activation and repeat rate
        cols = st.columns(2)
        cols[0].metric("Supply Activation Rate", f"{supply_activation}%" if supply_activation is not None else "N/A")
        cols[1].metric("Repeat Transaction Rate", f"{repeat_rate}%" if repeat_rate is not None else "N/A")

        st.markdown("---")

        # GMV over time
        if not bookings.empty:
            bk = bookings.copy()
            bk["date"] = pd.to_datetime(bk.booked_at).dt.date
            gmv_by_date = bk.groupby("date").price.sum().reset_index()
            fig_gmv = px.bar(gmv_by_date, x="date", y="price", title="GMV by Date", labels={"price":"GMV"})
            st.plotly_chart(fig_gmv, use_container_width=True)

        # Top listings by bookings
        if not bookings.empty:
            top = bookings.groupby("listing_id").size().reset_index(name="bookings")
            top = top.merge(listings[["listing_id","title","seller_id"]], on="listing_id", how="left")
            top_sorted = top.sort_values("bookings", ascending=False).head(12)
            fig_top = px.bar(top_sorted, x="bookings", y="title", orientation="h", color="seller_id", title="Top Listings by Bookings")
            st.plotly_chart(fig_top, use_container_width=True)

        # Time to match distribution
        if 'ttm_days' in locals() and time_to_match is not None:
            fig_ttm = px.histogram(merged, x="ttm_days", nbins=20, title="Time to Match (days)")
            st.plotly_chart(fig_ttm, use_container_width=True)

        # Listings by category
        if not listings.empty and "category" in listings.columns:
            cat = listings.groupby("category").size().reset_index(name="count").sort_values("count", ascending=False)
            fig_cat = px.pie(cat, names="category", values="count", title="Listings by Category")
            st.plotly_chart(fig_cat, use_container_width=True)

        st.markdown("---")
        st.markdown("### Recent Bookings")
        st.dataframe(bookings.sort_values("booked_at", ascending=False).reset_index(drop=True))

        st.markdown("---")

        # Supply growth (jobs cumulative)
        growth = jobs.assign(posted_at=pd.to_datetime(jobs.posted_at)).sort_values("posted_at").groupby("posted_at").size().cumsum().reset_index(name="cumulative")
        fig_growth = px.line(growth, x="posted_at", y="cumulative", title="Listings Growth Over Time")
        st.plotly_chart(fig_growth, use_container_width=True)

        # Views vs Applications over time
        ev = events.copy()
        ev["date"] = pd.to_datetime(ev.timestamp).dt.date
        voa = ev[ev.event_type.isin(["job_viewed", "job_applied"])].groupby(["date", "event_type"]).size().reset_index(name="count")
        if not voa.empty:
            fig_voa = px.line(voa, x="date", y="count", color="event_type", title="Views vs Applications Over Time")
            st.plotly_chart(fig_voa, use_container_width=True)

        # Top skills demand
        top_skills = jobs.groupby("skill").size().reset_index(name="count").sort_values("count", ascending=False)
        if not top_skills.empty:
            fig_skills = px.bar(top_skills, x="skill", y="count", title="Jobs by Skill")
            st.plotly_chart(fig_skills, use_container_width=True)

        # Top companies by listings and applications
        comp_list = jobs.groupby("company").size().reset_index(name="listings").sort_values("listings", ascending=False).head(12)
        apps = events[events.event_type == "job_applied"].groupby("job_id").size().reset_index(name="applications")
        apps = apps.merge(jobs[["job_id", "company"]], on="job_id", how="left")
        comp_apps = apps.groupby("company").applications.sum().reset_index().sort_values("applications", ascending=False).head(12)

        cols = st.columns(2)
        if not comp_list.empty:
            cols[0].plotly_chart(px.bar(comp_list, x="company", y="listings", title="Top Companies by Listings"), use_container_width=True)
        if not comp_apps.empty:
            cols[1].plotly_chart(px.bar(comp_apps, x="company", y="applications", title="Top Companies by Applications"), use_container_width=True)

        st.markdown("---")
        st.markdown("### Events log (recent)")
        st.dataframe(events.sort_values("timestamp", ascending=False).head(200))


def main():
    st.title("PlaceMux Marketplace Dashboard")
    st.markdown("Select a module from the sidebar to view analytics.")

    init_session()

    module = st.sidebar.selectbox("Module", ["Marketplace Liquidity Analytics", "Job Supply Analytics"]) 

    if module == "Job Supply Analytics":
        st.header("Job Supply Analytics")
        post_job_form()
        filters = sidebar_filters()
        filtered_jobs, filtered_candidates, filtered_events = apply_filters(filters)
        job_list_and_actions(filtered_jobs, filtered_candidates)
        charts_and_kpis(filtered_jobs, filtered_candidates, filtered_events, filters)
    else:
        st.header("Marketplace Liquidity Analytics")
        show_marketplace_liquidity()


if __name__ == "__main__":
    main()

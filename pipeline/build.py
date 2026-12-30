"""Rebuild the warehouse from data/: load every source, create the views, run the controls, export for BI.

    python -m pipeline.build             # everything
    python -m pipeline.build --no-export # skip the CSV export for BI

Exit code 1 if any control fails, and then output/bi/ is left empty: each run withdraws the previous export
before loading, so a CSV found there always comes from a run whose controls did not fail.
The database is derived: deleting output/clinic.db and rerunning gives the same result (keep output/.salt,
or every patient key changes).
"""
import csv, glob, os, sys
from . import load_bank, load_legacy_ehr, load_new_ehr, load_ops, load_reference, validate
from .common import HERE, OUT, connect, load_log

# order matters: reference first, legacy before new EHR (the new one updates patients the legacy inserted)
LOADERS = [
    ("reference", load_reference.load),
    ("legacy_ehr", load_legacy_ehr.load),
    ("new_ehr", load_new_ehr.load),
    ("bank", load_bank.load),
    ("card", load_ops.load_card),
    ("crm", load_ops.load_crm),
    ("marketing", load_ops.load_marketing),
    ("ai_agent", load_ops.load_ai_agent),
]


# What may leave the warehouse: aggregates and dimensions without patients. A new view is not exported until it is
# added here. Patient-level data (dim_patient, v_appointment, v_payment, v_crm_*) stays in output/clinic.db.
EXPORTS = ["dim_bank_category", "dim_date", "dim_procedure", "dim_provider",
           "v_attendance_by_lead_time", "v_card_reconciliation", "v_collections_monthly", "v_pnl_monthly",
           "v_schedule_monthly", "v_weekly"]


def withdraw(folder):
    for path in glob.glob(os.path.join(folder, "*.csv")):
        os.remove(path)


def export(con, folder):
    os.makedirs(folder, exist_ok=True)
    for name in EXPORTS:
        cur = con.execute(f"SELECT * FROM {name}")
        with open(os.path.join(folder, f"{name}.csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow([d[0] for d in cur.description])
            w.writerows(cur)
    return len(EXPORTS)


def main(argv=()):
    bi = os.path.join(OUT, "bi")
    withdraw(bi)
    con = connect()
    print("LOADS")
    for source, fn in LOADERS:
        with load_log(con, source) as state:
            fn(con, state)
    with open(os.path.join(HERE, "views.sql"), encoding="utf-8") as fh:
        con.executescript(fh.read())
    ok, _ = validate.run(con)
    if not ok:
        print("\nBI export blocked: at least one control fails (decision 6). output/bi/ is empty.")
    elif "--no-export" not in argv:
        print(f"\nexported {export(con, bi)} tables/views to output/bi/")
    con.close()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

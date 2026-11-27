import streamlit as st
import pandas as pd
import io

# -------------------------------
# Page Configuration
# -------------------------------
st.set_page_config(
    page_title="Outward Cheque Report",
    page_icon="📊",
    layout="centered"
)

st.title("Outward Cheque Status Report")
st.write("Upload your CSV file to generate the outward report.")

# -------------------------------
# Cheque Status Mapping
# -------------------------------

STATUS_MAPPING = {
    "Total Presented": [
        "CBS Clearing Transaction Api Failure",
        "CBS Reject Clearing Api Failure",
        "Passed",
        "CBS GL FundTransfer Api Failure",
        "Response Received",
        "Returned",
        "Service Charge not applicable",
        "CHI Reject"
    ],

    "NPCI Rejected": [
        "CHI Reject"
    ],

    # CBS API failures (Pending at NPCI, no rejection reason) are counted
    # here, mirroring "CBS Reject Clearing Api Failure" under Return.
    "Passed": [
        "Passed",
        "CBS Clearing Transaction Api Failure",
        "CBS GL FundTransfer Api Failure"
    ],

    "Return": [
        "CBS Reject Clearing Api Failure",
        "Returned",
        "Service Charge not applicable"
    ]
}

# Rows that are NOT summed in the tally (Total Presented is the control total)
CONTROL_ROW = "Total Presented"

# -------------------------------
# CSV Upload
# -------------------------------

uploaded_file = st.file_uploader(
    "Upload Source CSV File",
    type=["csv"]
)

# -------------------------------
# Generate Report
# -------------------------------

if uploaded_file is not None:

    try:
        df = pd.read_csv(uploaded_file)

        # Find cheque status column (case-insensitive)
        status_column = None

        for col in df.columns:
            if col.strip().lower() == "cheque status":
                status_column = col
                break

        if status_column is None:

            st.error(
                "Column 'cheque status' not found in uploaded CSV."
            )

        else:

            st.success("CSV file uploaded successfully!")

            st.write("Total Records:", len(df))

            if st.button("Generate Report", type="primary"):

                # Normalize status values
                cheque_status = (
                    df[status_column]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .str.casefold()
                )

                # Generate report counts
                report_data = []

                for outward, statuses in STATUS_MAPPING.items():

                    normalized_statuses = [
                        status.strip().casefold()
                        for status in statuses
                    ]

                    count = cheque_status.isin(
                        normalized_statuses
                    ).sum()

                    report_data.append({
                        "Outward": outward,
                        "Count": int(count)
                    })

                # Create report DataFrame
                report_df = pd.DataFrame(report_data)

                # Statuses in the file that are in no mapping list
                mapped = {
                    x.strip().casefold()
                    for lst in STATUS_MAPPING.values() for x in lst
                }
                unmapped = (
                    cheque_status[~cheque_status.isin(mapped)]
                    .value_counts()
                )
                st.session_state["unmapped"] = unmapped

                # Store report in session state
                st.session_state["report_df"] = report_df

        # -------------------------------
        # Display Generated Report
        # -------------------------------

        if "report_df" in st.session_state:

            report_df = st.session_state["report_df"]

            st.subheader("Generated Outward Report")

            st.dataframe(
                report_df,
                use_container_width=True,
                hide_index=True
            )

            unmapped = st.session_state.get("unmapped")
            if unmapped is not None and len(unmapped) > 0:
                st.info(
                    "Statuses not counted in any row (not presented): "
                    + ", ".join(
                        f"{k} ({v})" for k, v in unmapped.items()
                    )
                )

            # -------------------------------
            # Download Report
            # -------------------------------

            csv_buffer = io.BytesIO()

            report_df.to_csv(
                csv_buffer,
                index=False,
                encoding="utf-8-sig"
            )

            csv_buffer.seek(0)

            st.download_button(
                label="Download Report CSV",
                data=csv_buffer,
                file_name="Outward_Cheque_Report.csv",
                mime="text/csv",
                type="primary"
            )

            # -------------------------------
            # Tally Check
            # -------------------------------

            st.divider()

            if st.button("Tally Check", type="primary"):

                counts = dict(
                    zip(report_df["Outward"], report_df["Count"])
                )

                total_presented = int(counts[CONTROL_ROW])

                # Every row except the control total is part of the tally
                breakup = {
                    k: int(v) for k, v in counts.items()
                    if k != CONTROL_ROW
                }

                tally_total = sum(breakup.values())

                # Calculate difference
                difference = tally_total - total_presented

                st.subheader("Tally Check Result")

                st.write(
                    f"Total Presented: *{total_presented}*"
                )

                for name, value in breakup.items():
                    st.write(f"{name}: *{value}*")

                st.write(
                    f"Tally Total: *{tally_total}*"
                )

                # Compare counts
                if difference == 0:

                    st.success(
                        "Tallying Successfully! "
                        "All counts are matching."
                    )

                elif difference > 0:

                    st.error(
                        f"Not Tallying! "
                        f"{difference} records are MORE "
                        f"than Total Presented."
                    )

                else:

                    st.error(
                        f"Not Tallying! "
                        f"{abs(difference)} records are LESS "
                        f"than Total Presented."
                    )

    except Exception as e:

        st.error(f"Error processing CSV file: {e}")

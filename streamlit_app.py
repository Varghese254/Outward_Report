
import streamlit as st
import pandas as pd
import json
import streamlit.components.v1 as components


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

CONTROL_ROW = "Total Presented"
DISPLAY_ONLY_ROW = "Total Count"


# -------------------------------
# Tally Result Popup
# -------------------------------

@st.dialog("Tally Check Result")
def show_tally_popup():

    result = st.session_state.get("tally_result")

    if result is None:
        st.warning("No tally result available.")

    else:

        st.write(
            f"**Total Presented:** "
            f"{result['total_presented']}"
        )

        st.divider()

        st.markdown("### Tally Details")

        for name, value in result["breakup"].items():
            st.write(f"**{name}:** {value}")

        st.divider()

        st.write(
            f"**Tally Total:** {result['tally_total']}"
        )

        st.write(
            f"**Difference:** {abs(result['difference'])}"
        )

        st.divider()

        if result["status"] == "success":
            st.success(result["message"])
        else:
            st.error(result["message"])

    # Close Popup Button
    if st.button(
        "Close",
        type="primary",
        use_container_width=True
    ):
        st.session_state["show_tally_dialog"] = False
        st.rerun()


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

        # Find cheque status column
        # Case-insensitive matching
        status_column = None

        for col in df.columns:

            if col.strip().lower() == "cheque status":
                status_column = col
                break

        if status_column is None:

            st.error(
                "Column 'cheque status' not found "
                "in uploaded CSV."
            )

        else:

            st.success("CSV file uploaded successfully!")

            st.write("Total Records:", len(df))

            # -------------------------------
            # Generate Report Button
            # -------------------------------

            if st.button(
                "Generate Report",
                type="primary"
            ):

                # Normalize status values
                cheque_status = (
                    df[status_column]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .str.casefold()
                )

                # -------------------------------
                # Generate Report Counts
                # -------------------------------

                report_data = []

                # Total Count - First Row
                report_data.append({
                    "Outward": "Total Count",
                    "Count": int(len(df))
                })

                # Calculate counts for each status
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

                # Create Report DataFrame
                report_df = pd.DataFrame(report_data)

                # -------------------------------
                # Identify Unmapped Statuses
                # -------------------------------

                mapped = {
                    x.strip().casefold()
                    for lst in STATUS_MAPPING.values()
                    for x in lst
                }

                unmapped = (
                    cheque_status[
                        ~cheque_status.isin(mapped)
                    ]
                    .value_counts()
                )

                st.session_state["unmapped"] = unmapped
                st.session_state["report_df"] = report_df

                # Reset previous tally result
                st.session_state.pop("tally_result", None)

                st.session_state["show_tally_dialog"] = False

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

            # -------------------------------
            # Unmapped Statuses
            # -------------------------------

            unmapped = st.session_state.get("unmapped")

            if unmapped is not None and len(unmapped) > 0:

                st.info(
                    "Statuses not counted in any row "
                    "(not presented): "
                    + ", ".join(
                        f"{k} ({v})"
                        for k, v in unmapped.items()
                    )
                )

            # -------------------------------
            # Copy Report to Teams
            # -------------------------------

            st.divider()

            st.subheader("Copy Report")

            st.write(
                "Click the button below to copy the report "
                "and open Microsoft Teams."
            )

            # Generate HTML table
            table_html = report_df.to_html(
                index=False,
                border=1,
                justify="left"
            )

            # Style the HTML table
            styled_table = table_html.replace(
                '<table border="1"',
                '<table style="border-collapse:collapse;'
                'width:100%;font-family:Arial,sans-serif;'
                'font-size:14px;" border="1"'
            )

            styled_table = styled_table.replace(
                '<th>',
                '<th style="background-color:#e8e8e8;'
                'color:#000;padding:8px;text-align:left;'
                'border:1px solid #888;">'
            )

            styled_table = styled_table.replace(
                '<td>',
                '<td style="padding:8px;'
                'border:1px solid #888;">'
            )

            # Plain text fallback for clipboard
            plain_text = report_df.to_csv(
                index=False,
                sep="\t"
            )

            # Safely pass data to JavaScript
            html_json = json.dumps(styled_table)
            text_json = json.dumps(plain_text)

            components.html(
                f"""
                <button id="copyBtn"
                    style="
                        background-color:#262730;
                        color:white;
                        border:1px solid #555;
                        padding:10px 20px;
                        border-radius:8px;
                        cursor:pointer;
                        font-size:14px;
                        font-weight:500;
                    ">
                    📋 Copy Table & Open Teams
                </button>

                <span id="copyMessage"
                    style="
                        margin-left:12px;
                        font-size:13px;
                        font-family:Arial;
                    ">
                </span>

                <script>

                    const htmlContent = {html_json};
                    const textContent = {text_json};

                    const copyBtn =
                        document.getElementById("copyBtn");

                    const copyMessage =
                        document.getElementById("copyMessage");

                    copyBtn.addEventListener(
                        "click",
                        async function() {{

                            // Open Teams immediately from the click.
                            // Opening first helps avoid popup blockers.
                            const teamsWindow = window.open(
                                "https://teams.microsoft.com/",
                                "_blank"
                            );

                            copyMessage.innerText =
                                "Opening Teams and copying table...";

                            copyMessage.style.color = "#555";

                            try {{

                                // Copy formatted HTML and plain text.
                                // Teams can paste the table from clipboard.
                                const htmlBlob = new Blob(
                                    [htmlContent],
                                    {{type: "text/html"}}
                                );

                                const textBlob = new Blob(
                                    [textContent],
                                    {{type: "text/plain"}}
                                );

                                if (
                                    navigator.clipboard &&
                                    window.ClipboardItem
                                ) {{

                                    const clipboardItem =
                                        new ClipboardItem({{
                                            "text/html": htmlBlob,
                                            "text/plain": textBlob
                                        }});

                                    await navigator.clipboard.write([
                                        clipboardItem
                                    ]);

                                }} else {{

                                    // Fallback: copy plain text.
                                    const textArea =
                                        document.createElement("textarea");

                                    textArea.value = textContent;

                                    document.body.appendChild(textArea);

                                    textArea.select();

                                    const copied =
                                        document.execCommand("copy");

                                    document.body.removeChild(textArea);

                                    if (!copied) {{
                                        throw new Error(
                                            "Clipboard copy failed"
                                        );
                                    }}
                                }}

                                copyMessage.innerText =
                                    "✓ Table copied! Paste it into Teams using Ctrl + V.";

                                copyMessage.style.color = "green";

                                if (!teamsWindow) {{
                                    copyMessage.innerText +=
                                        " Allow popups to open Teams.";
                                }}

                            }} catch(error) {{

                                copyMessage.innerText =
                                    "Unable to copy. Allow clipboard access "
                                    "and try again.";

                                copyMessage.style.color = "red";

                                if (!teamsWindow) {{
                                    copyMessage.innerText +=
                                        " Teams popup was blocked.";
                                }}
                            }}

                        }}
                    );

                </script>
                """,
                height=60
            )

            # -------------------------------
            # Tally Check
            # -------------------------------

            st.divider()

            if st.button(
                "Tally Check",
                type="primary"
            ):

                # Get counts from report
                counts = dict(
                    zip(
                        report_df["Outward"],
                        report_df["Count"]
                    )
                )

                # Total Presented
                total_presented = int(
                    counts[CONTROL_ROW]
                )

                # Exclude Total Count and Total Presented
                breakup = {
                    k: int(v)
                    for k, v in counts.items()
                    if k not in [
                        CONTROL_ROW,
                        DISPLAY_ONLY_ROW
                    ]
                }

                # Calculate Tally Total
                tally_total = sum(breakup.values())

                # Calculate Difference
                difference = tally_total - total_presented

                # -------------------------------
                # Determine Tally Status
                # -------------------------------

                if difference == 0:

                    tally_message = (
                        "Tallying Successfully! "
                        "All counts are matching."
                    )

                    tally_status = "success"

                elif difference > 0:

                    tally_message = (
                        f"Not Tallying! {difference} records "
                        "are MORE than Total Presented."
                    )

                    tally_status = "error"

                else:

                    tally_message = (
                        f"Not Tallying! {abs(difference)} records "
                        "are LESS than Total Presented."
                    )

                    tally_status = "error"

                # Store Tally Result
                st.session_state["tally_result"] = {
                    "total_presented": total_presented,
                    "breakup": breakup,
                    "tally_total": tally_total,
                    "difference": difference,
                    "message": tally_message,
                    "status": tally_status
                }

                # Open popup
                st.session_state["show_tally_dialog"] = True

            # -------------------------------
            # Display Tally Popup
            # -------------------------------

            if st.session_state.get("show_tally_dialog", False):

                show_tally_popup()

    except Exception as e:

        st.error(f"Error processing CSV file: {e}")

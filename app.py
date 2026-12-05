from flask import Flask, request, jsonify, render_template, send_file
import pandas as pd
import io
import base64
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from fpdf import FPDF
import os

app = Flask(__name__)
global_df = None 
global_null_mask = None

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    global global_df, global_null_mask
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Only CSV files are allowed'}), 400

    strategy = request.form.get('strategy', 'drop') 
    
    try:
        df = pd.read_csv(file)
        global_null_mask = df.isna() 
        if strategy == 'drop':
            df = df.dropna()
            global_null_mask = pd.DataFrame(False, index=df.index, columns=df.columns)
        elif strategy == 'fillmean':
            df = df.fillna(df.mean(numeric_only=True))
        elif strategy == 'fillmedian':
            df = df.fillna(df.median(numeric_only=True))
            
        global_df = df
        preview_data = df.head(3).to_dict(orient='records')
        preview_mask = global_null_mask.head(3).to_dict(orient='records')
        
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()

        return jsonify({
            'message': 'File processed successfully',
            'preview': preview_data, # Table Data
            'preview_mask': preview_mask, # Table Data without AutoFill
            'numeric_columns': numeric_cols,
            'all_columns_count': len(df.columns), # For Step 5 split incase
            'total_rows': len(df)
        })
    except Exception as e:
        return jsonify({'error': f'Failed to process CSV: {str(e)}'}), 400

@app.route('/describe', methods=['POST'])
def describe_data():
    global global_df
    if global_df is None:
        return jsonify({'error': 'No data available. Please upload file first.'}), 400

    try:
        data = request.json
        selected_cols = data.get('columns', [])
        selected_metrics = data.get('metrics', []) #
        
        stats_df = global_df[selected_cols].describe().round(4)
        
        # I dont like the original name
        rename_map = {
            'count': 'Count', 'mean': 'Mean (Average)', 'std': 'Standard Deviation',
            'min': 'Minimum', '25%': '25th Percentile', '50%': 'Median',
            '75%': '75th Percentile', 'max': 'Maximum'
        }
        stats_df = stats_df.rename(index=rename_map)
        
        if selected_metrics:
            stats_df = stats_df.loc[stats_df.index.intersection(selected_metrics)]
        
        stats_dict = stats_df.to_dict()
        return jsonify(stats_dict)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/ttest', methods=['POST'])
def t_test():
    global global_df
    if global_df is None:
        return jsonify({'error': 'No data available. Please upload file first.'}), 400

    try:
        data = request.json
        col1 = data.get('col1')
        col2 = data.get('col2')
        threshold = float(data.get('threshold', 0.05))
        
        # Just incase if HTML didnt block it
        if threshold < 0 or threshold > 1:
            return jsonify({'error': 'P-value threshold must be between 0 and 1.'}), 400

        # python so good i dont need to make t-test myself
        data1 = global_df[col1].dropna()
        data2 = global_df[col2].dropna()
        t_stat, p_value = stats.ttest_ind(data1, data2)
        
        result_str = "Reject Null Hypothesis (Significant)" if p_value < threshold else "Fail to Reject Null Hypothesis (Not Significant)"

        return jsonify({
            't_statistic': round(float(t_stat), 4),
            'p_value': round(float(p_value), 4),
            'result': result_str
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/plot', methods=['POST'])
def plot_data():
    global global_df
    if global_df is None:
        return jsonify({'error': 'No data available.'}), 400

    try:
        columns = request.json.get('columns', [])
        images_data = []

        for col in columns:
            fig, ax = plt.subplots(figsize=(6, 4))
            n, bins, patches = ax.hist(global_df[col].dropna(), bins=10, edgecolor='black', color='#3498db')
            
            bin_centers = 0.5 * (bins[:-1] + bins[1:])
            ax.set_xticks(bin_centers)
            ax.set_xticklabels([f"{center:.1f}" for center in bin_centers], rotation=45, ha='right')
            
            ax.set_title(f'Histogram of {col}')
            ax.set_xlabel(col)
            ax.set_ylabel('Frequency')
            fig.tight_layout()
            
            img_buf = io.BytesIO()
            fig.savefig(img_buf, format='png', bbox_inches='tight')
            img_buf.seek(0)
            plt.close(fig)
            
            img_base64 = base64.b64encode(img_buf.getvalue()).decode('utf-8')
            images_data.append({'column': col, 'image': f'data:image/png;base64,{img_base64}'})
            
        return jsonify({'images': images_data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/export', methods=['POST'])
def export_pdf():
    global global_df, global_null_mask
    if global_df is None:
        return jsonify({'error': 'No data available.'}), 400

    try:
        config = request.json
        stats_cols = config.get('stats_columns', [])
        stats_metrics = config.get('stats_metrics', [])
        ttest_config = config.get('ttest_config', {})
        plot_cols = config.get('plot_columns', [])
        include_all_data = config.get('include_all_data', False) # New Flag

        pdf = FPDF()
        pdf.add_page()
        
        # 1. Title
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(200, 10, txt="Statistical Analysis Report", ln=True, align='C')
        pdf.ln(10)

        # 2. Descriptive Statistics
        if stats_cols:
            pdf.set_font("Arial", 'B', 14)
            pdf.cell(200, 10, txt="Descriptive Statistics", ln=True)
            pdf.set_font("Arial", size=10)
            
            stats_df = global_df[stats_cols].describe().round(2)
            rename_map = {
                'count': 'Count', 'mean': 'Mean (Average)', 'std': 'Standard Deviation',
                'min': 'Minimum', '25%': '25th Percentile', '50%': 'Median',
                '75%': '75th Percentile', 'max': 'Maximum'
            }
            stats_df = stats_df.rename(index=rename_map)

            for col in stats_cols:
                pdf.set_font("Arial", 'B', 11)
                pdf.cell(0, 10, txt=f"Column: {col}", ln=True)
                pdf.set_font("Arial", size=10)
                
                for metric, val in stats_df[col].items():
                    if not stats_metrics or metric in stats_metrics:
                        pdf.cell(0, 8, txt=f"  - {metric}: {val}", ln=True)
                        
                pdf.ln(3)
            pdf.ln(5)

        # 3. T-Test Results
        if ttest_config and ttest_config.get('col1') != ttest_config.get('col2'):
            pdf.set_font("Arial", 'B', 14)
            pdf.cell(200, 10, txt="T-Test Results", ln=True)
            pdf.set_font("Arial", size=11)
            
            c1, c2 = ttest_config.get('col1'), ttest_config.get('col2')
            t_stat, p_val = stats.ttest_ind(global_df[c1].dropna(), global_df[c2].dropna())
            result_str = "Significant" if p_val < ttest_config.get('threshold', 0.05) else "Not Significant"
            
            pdf.cell(0, 8, txt=f"Comparing: {c1} vs {c2}", ln=True)
            pdf.cell(0, 8, txt=f"T-Statistic: {round(float(t_stat), 4)}", ln=True)
            pdf.cell(0, 8, txt=f"P-Value: {round(float(p_val), 4)}", ln=True)
            pdf.cell(0, 8, txt=f"Result: {result_str}", ln=True)
            pdf.ln(10)

        # 4. Histogram Graphs
        if plot_cols:
            pdf.add_page()
            pdf.set_font("Arial", 'B', 14)
            pdf.cell(200, 10, txt="Data Visualization", ln=True)
            
            for col in plot_cols:
                fig, ax = plt.subplots(figsize=(6, 4))
                n, bins, patches = ax.hist(global_df[col].dropna(), bins=10, edgecolor='black', color='#3498db')
                bin_centers = 0.5 * (bins[:-1] + bins[1:])
                ax.set_xticks(bin_centers)
                ax.set_xticklabels([f"{center:.1f}" for center in bin_centers], rotation=45, ha='right')
                ax.set_title(f'Histogram of {col}')
                ax.set_xlabel(col)
                ax.set_ylabel('Frequency')
                fig.tight_layout()
                
                temp_img = f"temp_{col}.png"
                fig.savefig(temp_img, format='png', bbox_inches='tight')
                plt.close(fig)
                
                pdf.image(temp_img, x=10, y=None, w=150)
                pdf.ln(5)
                os.remove(temp_img)

        # 5. Include Full CSV Data
        if include_all_data:
            cols = global_df.columns.tolist()
            
            # Split columns into chunks of 12 to prevent width crashes
            chunk_size = 12
            col_chunks = [cols[i:i + chunk_size] for i in range(0, len(cols), chunk_size)]

            for chunk_idx, current_chunk in enumerate(col_chunks):
                # Switch to LANDSCAPE mode for the data table
                pdf.add_page(orientation='L') 
                pdf.set_font("Arial", 'B', 14)
                
                # Title showing which columns are on this page
                title = f"Full Dataset (Columns {chunk_idx * chunk_size + 1} to {chunk_idx * chunk_size + len(current_chunk)})"
                pdf.cell(0, 10, txt=title, ln=True) 
                pdf.ln(5)
                
                # Calculate dynamic width 
                usable_width = pdf.w - 2 * pdf.l_margin
                col_width = usable_width / len(current_chunk)
                
                # Draw Headers for this chunk
                pdf.set_font("Arial", 'B', 8)
                pdf.set_fill_color(200, 220, 255) 
                for col in current_chunk:
                    pdf.cell(col_width, 8, txt=str(col)[:15], border=1, align='C', fill=True)
                pdf.ln()

                # Draw Rows
                pdf.set_font("Arial", size=8)
                for index, row in global_df.iterrows():
                    if pdf.get_y() > 185:
                        pdf.add_page(orientation='L')
                        pdf.set_font("Arial", 'B', 8)
                        pdf.set_fill_color(200, 220, 255)
                        for col in current_chunk:
                            pdf.cell(col_width, 8, txt=str(col)[:15], border=1, align='C', fill=True)
                        pdf.ln()
                        pdf.set_font("Arial", size=8)

                    for col_name in current_chunk:
                        val = row[col_name]
                        is_filled = global_null_mask.loc[index, col_name] 
                        
                        if is_filled:
                            pdf.set_text_color(255, 0, 0) 
                            pdf.set_fill_color(255, 230, 230) 
                            fill = True
                        else:
                            pdf.set_text_color(0, 0, 0) 
                            fill = False

                        val_str = str(val)
                        if len(val_str) > 18:
                            val_str = val_str[:15] + "..."
                            
                        pdf.cell(col_width, 6, txt=val_str, border=1, align='C', fill=fill)
                    
                    pdf.ln()
                    pdf.set_text_color(0, 0, 0)

        # Output PDF
        pdf_output = io.BytesIO()
        pdf_output.write(pdf.output())
        pdf_output.seek(0)
        
        return send_file(
            pdf_output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name='analysis_report.pdf'
        )
    except Exception as e:
        return jsonify({'error': f'Failed to generate PDF: {str(e)}'}), 400

if __name__ == '__main__':
    app.run(debug=True)
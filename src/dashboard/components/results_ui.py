"""
Results visualization and analysis interface
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

from src.outputs.csv_handler import CSVHandler

class ResultsUI:
    """Results visualization interface"""
    
    def __init__(self):
        self.csv_handler = CSVHandler()
    
    def render_results_dashboard(self):
        """Render the complete results dashboard"""
        st.header("📊 Results Dashboard")
        
        # Load latest results
        results_df = self.load_latest_results()
        
        if results_df.empty:
            st.info("📝 No results yet. Process some papers first!")
            return
        
        # Results overview
        self.render_results_overview(results_df)
        
        st.divider()
        
        # Visualizations
        self.render_visualizations(results_df)
        
        st.divider()
        
        # Detailed results table
        self.render_detailed_results(results_df)
        
        st.divider()
        
        # Export options
        self.render_export_options(results_df)
    
    def load_latest_results(self):
        """Load the most recent results"""
        try:
            # Get the latest CSV file
            latest_csv = self.csv_handler.get_latest_csv()
            if latest_csv.exists():
                df = pd.read_csv(latest_csv)
                return df
            else:
                return pd.DataFrame()
        except Exception as e:
            st.error(f"Failed to load results: {e}")
            return pd.DataFrame()
    
    def render_results_overview(self, df):
        """Render results overview metrics"""
        st.subheader("📈 Results Summary")
        
        # Key metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("📚 Total Papers", len(df))
        
        with col2:
            avg_score = df['Average_Score'].mean() if 'Average_Score' in df.columns else 0
            st.metric("⭐ Avg Score", f"{avg_score:.2f}")
        
        with col3:
            total_citations = df['Citations'].sum() if 'Citations' in df.columns else 0
            st.metric("📖 Total Citations", f"{total_citations:,}")
        
        with col4:
            models_used = df['Model_Used'].nunique() if 'Model_Used' in df.columns else 0
            st.metric("🤖 Models Used", models_used)
        
        with col5:
            papers_with_citations = len(df[df['Citations'] > 0]) if 'Citations' in df.columns else 0
            st.metric("🔗 With Citations", papers_with_citations)
    
    def render_visualizations(self, df):
        """Render data visualizations"""
        st.subheader("📊 Data Visualizations")
        
        # Create tabs for different visualizations
        tab1, tab2, tab3, tab4 = st.tabs(["Score Distribution", "Citations Analysis", "Model Performance", "Timeline"])
        
        with tab1:
            self.render_score_distribution(df)
        
        with tab2:
            self.render_citations_analysis(df)
        
        with tab3:
            self.render_model_performance(df)
        
        with tab4:
            self.render_timeline_analysis(df)
    
    def render_score_distribution(self, df):
        """Render score distribution charts"""
        if 'Average_Score' not in df.columns:
            st.warning("No scoring data available")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Average score histogram
            fig_hist = px.histogram(
                df, 
                x='Average_Score', 
                nbins=20,
                title="Distribution of Average Scores",
                labels={'Average_Score': 'Average Score', 'count': 'Number of Papers'}
            )
            st.plotly_chart(fig_hist, use_container_width=True)
        
        with col2:
            # Score categories breakdown
            score_categories = []
            for score in df['Average_Score']:
                if score >= 8:
                    score_categories.append("Excellent (8-10)")
                elif score >= 6:
                    score_categories.append("Good (6-8)")
                elif score >= 4:
                    score_categories.append("Average (4-6)")
                else:
                    score_categories.append("Below Average (<4)")
            
            df_categories = pd.DataFrame({'Category': score_categories})
            category_counts = df_categories['Category'].value_counts()
            
            fig_pie = px.pie(
                values=category_counts.values,
                names=category_counts.index,
                title="Score Categories"
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        
        # Individual dimension scores
        dimension_cols = ['Novelty_Score', 'Methodology_Score', 'Impact_Score', 'Clarity_Score']
        available_dims = [col for col in dimension_cols if col in df.columns]
        
        if available_dims:
            st.subheader("Individual Dimension Scores")
            
            # Box plot for dimension comparison
            dimension_data = []
            for dim in available_dims:
                for score in df[dim]:
                    dimension_data.append({
                        'Dimension': dim.replace('_Score', ''),
                        'Score': score
                    })
            
            df_dims = pd.DataFrame(dimension_data)
            fig_box = px.box(
                df_dims, 
                x='Dimension', 
                y='Score',
                title="Score Distribution by Dimension"
            )
            st.plotly_chart(fig_box, use_container_width=True)
    
    def render_citations_analysis(self, df):
        """Render citations analysis"""
        if 'Citations' not in df.columns:
            st.warning("No citation data available")
            return
        
        # Filter out papers with no citations for some visualizations
        cited_papers = df[df['Citations'] > 0]
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Citation distribution
            if len(cited_papers) > 0:
                fig_citations = px.histogram(
                    cited_papers,
                    x='Citations',
                    nbins=20,
                    title="Citation Distribution (Papers with Citations)"
                )
                st.plotly_chart(fig_citations, use_container_width=True)
            else:
                st.info("No papers with citations found")
        
        with col2:
            # Score vs Citations scatter plot
            if 'Average_Score' in df.columns and len(cited_papers) > 0:
                fig_scatter = px.scatter(
                    cited_papers,
                    x='Citations',
                    y='Average_Score',
                    title="Score vs Citations",
                    hover_data=['Title'] if 'Title' in df.columns else None
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
        
        # Top cited papers
        if len(cited_papers) > 0:
            st.subheader("📚 Most Cited Papers")
            top_cited = cited_papers.nlargest(10, 'Citations')[['Title', 'Citations', 'Average_Score']].head(5)
            st.dataframe(top_cited, use_container_width=True, hide_index=True)
    
    def render_model_performance(self, df):
        """Render model performance analysis"""
        if 'Model_Used' not in df.columns:
            st.warning("No model usage data available")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Model usage distribution
            model_counts = df['Model_Used'].value_counts()
            fig_models = px.pie(
                values=model_counts.values,
                names=model_counts.index,
                title="Model Usage Distribution"
            )
            st.plotly_chart(fig_models, use_container_width=True)
        
        with col2:
            # Average scores by model
            if 'Average_Score' in df.columns:
                model_scores = df.groupby('Model_Used')['Average_Score'].agg(['mean', 'count']).reset_index()
                fig_model_scores = px.bar(
                    model_scores,
                    x='Model_Used',
                    y='mean',
                    title="Average Score by Model",
                    labels={'mean': 'Average Score', 'Model_Used': 'Model'}
                )
                st.plotly_chart(fig_model_scores, use_container_width=True)
        
        # Model performance table
        if 'Average_Score' in df.columns:
            st.subheader("🤖 Model Performance Summary")
            model_stats = df.groupby('Model_Used').agg({
                'Average_Score': ['mean', 'std', 'count'],
                'Citations': 'mean' if 'Citations' in df.columns else lambda x: 0
            }).round(2)
            
            model_stats.columns = ['Avg Score', 'Std Dev', 'Papers', 'Avg Citations']
            st.dataframe(model_stats, use_container_width=True)
    
    def render_timeline_analysis(self, df):
        """Render timeline analysis"""
        if 'Processing_Date' not in df.columns:
            st.warning("No processing date data available")
            return
        
        try:
            # Convert processing date to datetime
            df['Processing_Date'] = pd.to_datetime(df['Processing_Date'])
            
            # Papers processed over time
            daily_counts = df.groupby(df['Processing_Date'].dt.date).size().reset_index()
            daily_counts.columns = ['Date', 'Papers_Processed']
            
            fig_timeline = px.line(
                daily_counts,
                x='Date',
                y='Papers_Processed',
                title="Papers Processed Over Time",
                markers=True
            )
            st.plotly_chart(fig_timeline, use_container_width=True)
            
            # Average scores over time
            if 'Average_Score' in df.columns:
                daily_scores = df.groupby(df['Processing_Date'].dt.date)['Average_Score'].mean().reset_index()
                daily_scores.columns = ['Date', 'Average_Score']
                
                fig_scores_timeline = px.line(
                    daily_scores,
                    x='Date',
                    y='Average_Score',
                    title="Average Scores Over Time",
                    markers=True
                )
                st.plotly_chart(fig_scores_timeline, use_container_width=True)
                
        except Exception as e:
            st.error(f"Error processing timeline data: {e}")
    
    def render_detailed_results(self, df):
        """Render detailed results table"""
        st.subheader("📋 Detailed Results")
        
        # Search and filter options
        col1, col2, col3 = st.columns(3)
        
        with col1:
            search_term = st.text_input("🔍 Search papers:", placeholder="Enter title, author, or keyword")
        
        with col2:
            min_score = st.slider("Minimum Score:", 0.0, 10.0, 0.0, 0.1)
        
        with col3:
            sort_by = st.selectbox("Sort by:", 
                                 options=['Average_Score', 'Citations', 'Processing_Date', 'Title'],
                                 index=0)
        
        # Apply filters
        filtered_df = df.copy()
        
        if search_term:
            mask = df.apply(lambda row: search_term.lower() in str(row).lower(), axis=1)
            filtered_df = df[mask]
        
        if 'Average_Score' in filtered_df.columns:
            filtered_df = filtered_df[filtered_df['Average_Score'] >= min_score]
        
        # Sort results
        if sort_by in filtered_df.columns:
            filtered_df = filtered_df.sort_values(sort_by, ascending=False)
        
        # Display results
        if not filtered_df.empty:
            st.dataframe(
                filtered_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "DOI_Link": st.column_config.LinkColumn(
                        "DOI Link",
                        help="Click to view paper"
                    ),
                    "Average_Score": st.column_config.ProgressColumn(
                        "Average Score",
                        help="Overall paper score",
                        min_value=0,
                        max_value=10,
                    ),
                }
            )
            
            st.info(f"Showing {len(filtered_df)} of {len(df)} papers")
        else:
            st.warning("No papers match your search criteria")
    
    def render_export_options(self, df):
        """Render export and download options"""
        st.subheader("💾 Export Options")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Download full CSV
            csv_data = df.to_csv(index=False)
            st.download_button(
                label="⬇️ Download Full CSV",
                data=csv_data,
                file_name=f"research_results_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
        
        with col2:
            # Download summary report
            summary = self.csv_handler.export_summary()
            if summary:
                summary_text = self._format_summary_report(summary)
                st.download_button(
                    label="📊 Download Summary Report",
                    data=summary_text,
                    file_name=f"summary_report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.txt",
                    mime="text/plain"
                )
        
        with col3:
            # Export filtered results
            if st.button("🎯 Export Current View"):
                st.info("Export current filtered view functionality")
    
    def _format_summary_report(self, summary):
        """Format summary data into a readable report"""
        report = f"""Research Paper Scoring Summary Report
Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}

OVERVIEW
========
Total Papers Analyzed: {summary.get('total_papers', 0)}
Papers with Citations: {summary.get('papers_with_citations', 0)}
Average Citation Count: {summary.get('avg_citations', 0):.2f}

SCORING RESULTS
===============
Average Novelty Score: {summary.get('avg_novelty_score', 0):.2f}
Average Methodology Score: {summary.get('avg_methodology_score', 0):.2f}
Average Impact Score: {summary.get('avg_impact_score', 0):.2f}
Average Clarity Score: {summary.get('avg_clarity_score', 0):.2f}
Overall Average Score: {summary.get('avg_overall_score', 0):.2f}

MODEL USAGE
===========
"""
        
        models_used = summary.get('models_used', {})
        for model, count in models_used.items():
            report += f"{model}: {count} papers\n"
        
        return report

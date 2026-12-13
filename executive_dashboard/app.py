"""Maryland overtime executive dashboard. Read-only, offline analysis snapshots."""
from pathlib import Path
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='Maryland | Overtime intelligence', page_icon='📊', layout='wide')
ROOT = Path(__file__).resolve().parent
NAVY, BLUE, AMBER = '#173B57', '#6497B1', '#B45309'
DPSCS = 'Q00'

def money(x):
    return 'Unavailable' if pd.isna(x) else f'${x/1e6:,.2f}M'

def pct(x):
    return 'Unavailable' if pd.isna(x) else f'{x:,.1f}%'

def load(folder, name):
    return pd.read_csv(folder / (name + '.csv'), dtype={'Agency Code':str, 'Unit Code':str})

def chart(fig):
    fig.update_layout(template='plotly_white', margin=dict(l=10,r=15,t=25,b=15), font=dict(size=13), legend_title_text='', hoverlabel=dict(namelength=-1))
    st.plotly_chart(fig, use_container_width=True)

def trend(df, cols, labels, ylabel, scale=1):
    d=df.copy(); d['Fiscal Year']=d['Fiscal Year'].astype(int)
    d=d.set_index('Fiscal Year').reindex(range(d['Fiscal Year'].min(),d['Fiscal Year'].max()+1))
    fig=go.Figure()
    for i,(col,label) in enumerate(zip(cols,labels)):
        fig.add_scatter(x=d.index,y=d[col]/scale,mode='lines+markers',name=label,connectgaps=False,line=dict(color=[NAVY,BLUE,AMBER][i],width=3),hovertemplate='FY%{x}: %{y:,.2f}<extra>'+label+'</extra>')
    fig.update_layout(xaxis=dict(dtick=1,title='Fiscal year'),yaxis_title=ylabel)
    return fig

def bars(df, x, y, label, color=NAVY):
    fig=px.bar(df,x=x,y=y,orientation='h',labels={x:label,y:''},color_discrete_sequence=[color])
    fig.update_layout(yaxis={'categoryorder':'total ascending'},height=max(300, 38*len(df)+80))
    return fig

def download(df,name):
    st.download_button('Download '+name,df.to_csv(index=False).encode(),name+'.csv','text/csv',key=name)

st.sidebar.title('MARYLAND / GMI')
st.sidebar.caption('Executive decision support · FY2025 assessment')
folder = ROOT / "data"
#folder=Path(st.sidebar.text_input('Analysis output folder',value=os.environ.get('OVERTIME_DATA_DIR',str(ROOT/'data')))).expanduser()
try:
    annual=load(folder,'Statewide_Overtime').sort_values('Fiscal Year')
    panel=load(folder,'Agency_Overtime_FTE')
    growth=load(folder,'Agency_Growth')
    rec=load(folder,'Growth_Reconciliation').iloc[0]
    hist=load(folder,'Historical_Matched_Indexed_Trends')
    recent=load(folder,'Recent_Matched_Indexed_Trends')
    units=load(folder,'DPSCS_Unit_Overtime')
    dps=load(folder,'DPSCS_Staffing_Trends').sort_values('Fiscal Year')
    peer=load(folder,'Interstate_Overtime_Benchmark')
    #validation=load(folder,'Validation_Summary')
    statewide_fte=load(folder,'Statewide_FTE')
except (OSError,ValueError,KeyError) as exc:
    st.error("The dashboard data could not be loaded"); st.stop()
for df in [annual,panel,hist,recent,dps,statewide_fte]:
    df['Fiscal Year']=df['Fiscal Year'].astype(int)
years=sorted(annual['Fiscal Year'].unique())
if not {2019,2020,2023,2024,2025}.issubset(years):
    st.error('This assessment dashboard requires FY2019, 2020, 2023, 2024 and 2025 actuals.'); st.stop()
page = st.sidebar.radio(
    "Navigate",
    [
        "Executive overview",
        "Agency explorer",
        "Staffing & DPSCS",
        "Interstate context",
        "Decision scenarios"
    ]
)
#page=st.sidebar.radio('Navigate',['Executive overview','Agency explorer','Staffing & DPSCS','Interstate context','Decision scenarios','Data & methodology'])
st.sidebar.markdown('---')
st.sidebar.caption('Nominal dollars · actual expenditure only · FY2021–22 actuals unavailable in assessment extract. No live API calls.')
base=annual.set_index('Fiscal Year'); a25=base.loc[2025]; a23=base.loc[2023]
latest=panel[panel['Fiscal Year'].eq(2025)].sort_values('Total_Overtime',ascending=False).copy()
priority=latest[latest['Agency Code'].eq(DPSCS)].iloc[0]
priority_growth=growth[growth['Agency Code'].eq(DPSCS)].iloc[0]

st.title('Maryland overtime | '+page)
st.caption('GMI technical assessment · Executive analysis')
if page=='Executive overview':
    cols=st.columns(4)
    cols[0].metric('FY2025 overtime',money(a25.Total_Overtime),pct(a25.YoY_Growth_Pct)+' YoY',delta_color='inverse')
    cols[1].metric('FY2023–25 net increase',money(a25.Total_Overtime-a23.Total_Overtime),pct((a25.Total_Overtime/a23.Total_Overtime-1)*100),delta_color='inverse')
    cols[2].metric('DPSCS share',pct(priority.Total_Overtime/a25.Total_Overtime*100))
    cols[3].metric('Top 3 agency share',pct(latest.head(3).Total_Overtime.sum()/a25.Total_Overtime*100))
    st.info('Priority for investigation: DPSCS accounts for '+pct(priority_growth.Contribution_Pct)+' of net statewide FY2023–25 expenditure growth. Investigate staffing, overtime hours, pay rates and operational requirements before selecting interventions.')
    left,right=st.columns([1.15,1])
    with left:
        st.subheader('Actual overtime expenditure')
        chart(trend(annual,['Total_Overtime'],['Overtime'],'Nominal $ millions',1e6))
        st.caption('Line breaks indicate missing actual years; no interpolation.')
    with right:
        st.subheader('Largest FY2025 spenders')
        d=latest.head(5).assign(Millions=lambda x:x.Total_Overtime/1e6)
        chart(bars(d,'Millions','Agency Name','Nominal $ millions'))
    st.subheader('Recent annual growth slowed, but spending continued to rise')
    st.dataframe(annual[['Fiscal Year','Total_Overtime','YoY_Absolute_Change','YoY_Growth_Pct']].rename(columns={'Total_Overtime':'Overtime ($)','YoY_Absolute_Change':'Annual change ($)','YoY_Growth_Pct':'Annual growth (%)'}),hide_index=True,use_container_width=True)
    download(annual,'Statewide_Overtime')
elif page=='Agency explorer':
    year=st.selectbox('Fiscal year',years,index=len(years)-1)
    d=panel[panel['Fiscal Year'].eq(year)].copy(); total=d.Total_Overtime.sum()
    d['Share (%)']=d.Total_Overtime/total*100; d['Overtime ($M)']=d.Total_Overtime/1e6
    metric=st.radio('Rank by',['Overtime ($M)','Overtime_per_Funded_FTE'],horizontal=True,format_func=lambda x: 'Overtime expenditure' if x=='Overtime ($M)' else 'Overtime per funded FTE')
    n=st.slider('Number of agencies',5, min(25,len(d)),10)
    chart(bars(d.dropna(subset=[metric]).nlargest(n,metric),metric,'Agency Name','Nominal $ millions' if metric=='Overtime ($M)' else 'Dollars per funded FTE'))
    options=sorted(d['Agency Code'].unique()); names=panel.drop_duplicates('Agency Code').set_index('Agency Code')['Agency Name'].to_dict()
    agency=st.selectbox('Agency drilldown',options,index=options.index(DPSCS) if DPSCS in options else 0,format_func=lambda x:f'{names[x]} ({x})')
    row=d[d['Agency Code'].eq(agency)].iloc[0]; series=panel[panel['Agency Code'].eq(agency)]
    a,b,c=st.columns(3); a.metric('Overtime',money(row.Total_Overtime)); b.metric('Share of statewide overtime',pct(row['Share (%)'])); c.metric('Overtime per funded FTE','Unavailable' if pd.isna(row.Overtime_per_Funded_FTE) else f'${row.Overtime_per_Funded_FTE:,.0f}')
    chart(trend(series,['Total_Overtime'],['Overtime'],'Nominal $ millions',1e6))
    st.subheader('FY2023–25 growth contributors (fixed period)')
    g=growth.dropna(subset=['Absolute_Change']).copy(); g['Net change ($M)']=g.Absolute_Change/1e6
    chart(bars(g.nlargest(10,'Absolute_Change'),'Net change ($M)','Agency Name','Change in nominal $ millions',AMBER))
    st.caption(f'{int(rec.Comparable_Agencies)} agencies with both endpoints account for {rec.Comparable_Net_Share_Pct:.2f}% of net statewide growth; residual {money(rec.Unmatched_Net_Residual)}. Missing records are not treated as zero.')
    st.dataframe(growth[['Agency Name','2023','2024','2025','Absolute_Change','Contribution_Pct','YoY_2024_Pct','YoY_2025_Pct']],hide_index=True,use_container_width=True)
    download(d,'Agency_Year_Selection'); download(growth,'Agency_Growth')
elif page=='Staffing & DPSCS':
    st.subheader('Overtime versus funded staffing capacity')
    period=st.radio('Consistent agency cohort',['FY2023–25','FY2019–25'],horizontal=True)
    ix=recent if period=='FY2023–25' else hist
    chart(trend(ix,['Overtime_Index','FTE_Index'],['Overtime expenditure','Funded FTEs'],'Index (first observed year = 100)'))
    st.caption(f'Fixed cohort: {int(ix.Matched_Agencies.iloc[0])} agencies with recorded overtime and positive funded FTEs in every selected year. Divergence does not establish causality.')
    st.subheader('DPSCS | staffing-adjusted financial pressure')
    p23=dps.set_index('Fiscal Year').loc[2023]; p25=dps.set_index('Fiscal Year').loc[2025]
    a,b,c=st.columns(3); a.metric('FY2025 overtime',money(p25.Total_Overtime)); b.metric('FY2025 funded FTEs',f'{p25.Total_Funded_FTE:,.1f}'); c.metric('Overtime per funded FTE',f'${p25.Overtime_per_Funded_FTE:,.0f}')
    a,b=st.columns(2)
    with a: chart(trend(dps,['Total_Funded_FTE'],['Funded FTEs'],'Funded FTEs'))
    with b: chart(trend(dps,['Overtime_per_Funded_FTE'],['Overtime per funded FTE'],'Nominal dollars per funded FTE'))
    st.caption('Funded positions are authorized staffing capacity, not actual employees. This ratio is not individual overtime pay or hours.')
    st.subheader('Operational units | FY2025')
    u=units.copy(); u['Overtime ($M)']=u['2025']/1e6; u['Growth ($M)']=u.Recent_Change/1e6
    a,b=st.columns(2)
    with a: chart(bars(u.dropna(subset=['2025']),'Overtime ($M)','Unit Name','Nominal $ millions'))
    with b: chart(bars(u.dropna(subset=['Recent_Change']),'Growth ($M)','Unit Name','FY2023–25 change ($M)',AMBER))
    st.dataframe(u[['Unit Name','2023','2024','2025','Recent_Change','FY2025_Share_Pct']],hide_index=True,use_container_width=True)
    download(units,'DPSCS_Unit_Overtime')
elif page=='Interstate context':
    st.warning('Contextual comparisons only: fiscal and calendar years differ, as do payroll and fund coverage. No population or workforce normalization across states. Rounded Connecticut and New York values are previously transcribed; not independently reverified.')
    p=peer.copy(); p['Period label']=p.State+' · '+p.Reporting_Period.map({'Fiscal Year':'FY','Calendar Year':'CY'})+'2025'
    a,b=st.columns(2)
    with a:
        st.subheader('Reported 2025 overtime'); chart(px.bar(p,x='Period label',y='Overtime_2025_M',labels={'Overtime_2025_M':'Nominal $ millions','Period label':''},color_discrete_sequence=[NAVY]))
    with b:
        st.subheader('Reported annual growth'); chart(px.bar(p,x='Period label',y='YoY_Growth_Pct',labels={'YoY_Growth_Pct':'Growth (%)','Period label':''},color_discrete_sequence=[AMBER]))
    st.dataframe(p[['State','Benchmark_Role','Reporting_Period','Coverage','Overtime_2024','Overtime_2025','YoY_Growth_Pct','Provenance']],hide_index=True,use_container_width=True)
    st.caption('Reported growth is retained where published rather than recomputed from rounded totals. Massachusetts is a population-based selection, not a per-capita comparison.')
    for _,r in p.iterrows(): st.markdown(f"[{r.State} source]({r.Source_URL})")
    download(peer,'Interstate_Overtime_Benchmark')
elif page=='Decision scenarios':
    st.subheader('Illustrative DPSCS gross expenditure reduction')
    reduction=st.slider('Hypothetical reduction (%)',0.0,20.0,5.0,0.5)
    baseline=priority.Total_Overtime; savings=baseline*reduction/100
    a,b,c=st.columns(3); a.metric('FY2025 baseline',money(baseline)); b.metric('Illustrative gross reduction',money(savings)); c.metric('Remaining expenditure',money(baseline-savings))
    s=pd.DataFrame({'Reduction (%)':[1,3,5,10]}); s['Gross reduction ($)']=baseline*s['Reduction (%)']/100; s['Remaining overtime ($)']=baseline-s['Gross reduction ($)']
    chart(px.bar(s,x='Reduction (%)',y='Gross reduction ($)',color_discrete_sequence=[NAVY]))
    st.dataframe(s,hide_index=True,use_container_width=True); download(s,'DPSCS_Sensitivity')
    st.warning('Arithmetic scenarios only — not forecasts, targets or net savings. Replacement staffing, service continuity and safety requirements must be considered.')
    st.subheader('Recommended next step')
    st.write('Build a facility-by-pay-period model to forecast overtime hours and estimate expenditure using applicable pay rates. Test associations with staffing gaps, absences, shift coverage and workload; validate against later periods before operational use.')
    st.table(pd.DataFrame({'Potential data owner':['Central Payroll Bureau','DBM and DPSCS Human Resources','DPSCS Operations'],'Request':['Overtime and regular hours, earnings, pay rates, anonymized identifiers','Funded and filled positions, vacancies, turnover, job classifications','Shift schedules, absences, minimum staffing, facility workload']}))


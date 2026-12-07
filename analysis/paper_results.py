"""Build publication panels from the CURRENT notebook data only.
Layouts adapted from the author's offline work; no offline numerical data loaded.
"""
import runpy
import numpy as np
import pandas as pd

def build(n):
    root=n['ROOT']; out=root/'analysis/tables/paper'; out.mkdir(parents=True,exist_ok=True)
    a=n['annual']; scenarios=n['SCENARIOS']; years=n['YEARS']
    def save(df,name):
        df.to_csv(out/(name+'.csv'),index=False)
    def panel(df,category,year='Year',value='Value'):
        return df.groupby(['Scenario',year,category],as_index=False)[value].sum().rename(columns={'Scenario':'panel',year:'x',category:'series',value:'value'})
    save(a,'output_annual_production_merged')
    save(panel(n['power_all'],'Group'),'01_power_generation_use')
    parts=[]
    for scenario,frame in n['ts_normalized'].items():
        p=frame.rename_axis(index='x',columns='series').stack().rename('normalized_value').reset_index()
        p['panel']=scenario;p['value']=p.normalized_value
        parts.append(p)
    save(pd.concat(parts),'02_timeslice_dispatch_normalized')
    h=n['heat'].copy()
    hm={'HHI_Scrap_EAF':'HHI[Power]','HHI_Molten_Electrolysis':'HHI[Power]',
        'HLI_Direct_Electric':'HLI[Power]','HMI_Steam_Electric':'HMI[Power]',
        'HLI_Gas_Boiler':'HLI[Gas]','HLI_Oil_Boiler':'HLI[Oil]','HLI_H2_Boiler':'HLI[H2]',
        'HMI_HardCoal':'HMI[Hardcoal]'}
    h['series']=h.Technology.map(lambda t:hm.get(t,t.split('_',1)[0]+'['+t.split('_',1)[1]+']'))
    save(panel(h,'series'),'04a_industrial_heat')
    fm={'Gas_Natural':'Natural Gas','Gas_Bio':'Biogas','Gas_Synth':'Synthetic Gas'}
    for source,name in [(n['industrial_use'],'04b_industry_fuel'),(n['transport_use'],'06_transport_fuel')]:
        d=source.copy();d['series']=d.Fuel.replace(fm);d['Value']=-d.Value
        save(panel(d,'series'),name)
    parts=[]
    for (fuel,scenario),frame in n['modal_shares'].items():
        p=frame.rename_axis(index='x',columns='series').stack().rename('value').reset_index()
        p['panel']=fuel.replace('Mobility_','')+' · '+scenario;parts.append(p)
    save(pd.concat(parts),'05_transport_activity')
    e=n['sector_emissions'].rename_axis(columns='series').stack().rename('value').reset_index()
    save(e.rename(columns={'Scenario':'panel','Year':'x'}),'08_emissions')
    k=n['tech_investment'].rename(columns={'GrossInvestment_MEUR':'Gross_capex_model_units'})
    save(k,'paper_gross_capex_technology')
    g=n['generation'].groupby(['Scenario','Year','Region','Group'],as_index=False).Value.sum()
    save(g.rename(columns={'Group':'Technology','Value':'Generation_PJ'}),'spatial_generation')
    trade=a[a.Sector.eq('Trade')&a.Fuel.eq('Power')&a.Unit.eq('PJ')&a.Type.isin(['Import','Export'])]
    ix=pd.MultiIndex.from_product([[s+'_'+s for s in scenarios],years,n['regions']],names=['PathwayScenario','Year','Region'])
    net=trade.groupby(['PathwayScenario','Year','Region']).Value.sum().reindex(ix,fill_value=0).reset_index()
    save(net,'revised_net_power_imports')
    rows=[]
    def flow(mask,label):
        d=a[mask].copy();d['series']=label;rows.append(panel(d,'series'))
    flow(a.Fuel.eq('Gas_Natural')&a.Sector.eq('Trade')&a.Type.isin(['Import','Export']),'Gas[Net imports]')
    flow(a.Fuel.eq('Gas_Natural')&a.Technology.eq('R_Gas')&a.Type.eq('Production'),'Gas[Local]')
    flow(a.Fuel.eq('H2')&a.Technology.eq('X_Electrolysis')&a.Type.eq('Production'),'Electrolysis')
    for fuel,label in [('Gas_Natural','Gas'),('H2','H2')]:
        for sector in ['Power','Industry','Transportation','Buildings','Transformation']:
            flow(a.Fuel.eq(fuel)&a.Sector.eq(sector)&a.Type.eq('Use'),label+'['+{'Transportation':'Transport'}.get(sector,sector)+']')
    flows=pd.concat(rows);save(flows[flows.value.abs()>1e-7],'paper_gas_hydrogen')
    # Exact figures for the spatial investment interpretation.
    power=k[k.Sector.eq('Power')].groupby(['Scenario','Year','Region']).Gross_capex_model_units.sum()
    shares=100*power/power.groupby(level=['Scenario','Year']).transform('sum')
    save(shares.rename('Share_pct').reset_index(),'regional_power_investment_shares')
    runpy.run_path(str(root/'analysis/paper_figures.py'))
    return shares,net

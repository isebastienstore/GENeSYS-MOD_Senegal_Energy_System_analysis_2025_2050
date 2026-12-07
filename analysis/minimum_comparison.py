"""Compare explicit regional annual activity minima with reconstructed activity.
Inputs are live objects from analyse_senegal.ipynb (outputs/ and inputs/v2/).
No optimization, local-PC result data, or implicit zero minimum is introduced.
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

GROUPS = {
    'power': [('P_Oil','Oil-fired power','PJ/year'),('P_Gas_CCGT','CCGT (all fuels)','PJ/year')],
    'industry': [('HHI_BF_BOF','Blast furnace / BOF','PJ useful heat/year'),('HMI_Oil','Medium-temperature oil heat','PJ useful heat/year'),('HHI_H2DRI_EAF','Hydrogen DRI / EAF','PJ useful heat/year')],
    'transport': [('PSNG_Road_BEV','Passenger road BEV','billion passenger-km/year'),('PSNG_Rail_Electric','Passenger electric rail','billion passenger-km/year'),('FRT_Road_BEV','Freight road BEV','billion tonne-km/year'),('FRT_Rail_Electric','Freight electric rail','billion tonne-km/year'),('FRT_Road_H2','Freight road hydrogen','billion tonne-km/year')],
}


def build(minimum_check, recovered_activity, parameters, root):
    scenarios=['BAU','ID','NZ'];years=[2030,2035,2040,2045,2050];tol=1e-6
    directory=root/'analysis/figures/minima';directory.mkdir(parents=True,exist_ok=True)
    tables=root/'analysis/tables';keys=['Scenario','Year','Region','Technology']
    m=minimum_check.loc[minimum_check.Year.isin(years),keys+['Minimum','Source']].copy()
    assert not m.duplicated(keys).any(), 'Duplicate explicit bounds'
    assert set(m.Technology)=={t for group in GROUPS.values() for t,_,_ in group}
    assert not m.Region.isin(['World']).any()
    activity=recovered_activity.groupby(keys).Activity.sum().rename('Activity')
    m=m.merge(activity.reset_index(),on=keys,how='left',validate='one_to_one')
    assert m.Activity.notna().all(), 'Missing reconstructed activity for an explicit bound'
    m['Slack']=m.Activity-m.Minimum;m['At_bound']=m.Slack.abs()<=tol
    assert (m.Slack>=-tol).all(), 'Minimum violated beyond numerical tolerance'
    # Physical axis labels are allowed because output coefficients are unity for
    # these technologies. Check every observed region, mode and decision year.
    fuels={t:('Mobility_Passenger' if t.startswith('PSNG') else 'Mobility_Freight' if t.startswith('FRT') else 'Power' if t.startswith('P_') else 'Heat_Medium_Industrial' if t=='HMI_Oil' else 'Heat_High_Industrial') for t in m.Technology.unique()}
    a=recovered_activity[recovered_activity.Year.isin(years)&recovered_activity.Technology.isin(fuels)]
    checks=[]
    for r in a.itertuples():
        coefficient=parameters.regional('Par_OutputActivityRatio',r.Scenario,r.Region,r.Technology,r.Mode_of_operation,r.Year,fuel=fuels[r.Technology])
        checks.append((r.Scenario,r.Region,r.Year,r.Technology,r.Mode_of_operation,coefficient))
    coefficients=pd.DataFrame(checks,columns=['Scenario','Region','Year','Technology','Mode','OutputActivityRatio'])
    assert np.allclose(coefficients.OutputActivityRatio,1,atol=1e-10,rtol=0), 'Activity axes need conversion'
    national=activity.groupby(level=['Scenario','Year','Technology']).sum()
    bounded=m.groupby(['Scenario','Year','Technology']).agg(Minimum_sum=('Minimum','sum'),Covered_activity=('Activity','sum'),Regions_with_minimum=('Region','size'),Regions_at_bound=('At_bound','sum'))
    index=pd.MultiIndex.from_product([scenarios,years,list(fuels)],names=['Scenario','Year','Technology'])
    summary=bounded.reindex(index)
    summary['National_activity']=national.reindex(index,fill_value=0)
    summary['Explicit_minimum']=summary.Minimum_sum.notna()
    summary['Covered_slack']=summary.Covered_activity-summary.Minimum_sum
    summary['Outside_covered_regions']=summary.National_activity-summary.Covered_activity
    summary['All_regions_at_bound']=pd.Series(pd.NA,index=index,dtype='boolean')
    mask=summary.Explicit_minimum
    summary.loc[mask,'All_regions_at_bound']=(summary.loc[mask,'Regions_with_minimum']==summary.loc[mask,'Regions_at_bound'])
    assert summary.loc[mask,'Outside_covered_regions'].min()>-tol
    m.to_csv(tables/'minima_regional_comparison.csv',index=False)
    summary.to_csv(tables/'minima_national_comparison.csv')
    coefficients.to_csv(tables/'minima_output_coefficients.csv',index=False)
    counts=m.groupby(['Scenario','Year']).agg(Explicit_bounds=('Minimum','size'),At_bound=('At_bound','sum'),Min_slack=('Slack','min'))
    counts.to_csv(tables/'minima_binding_counts.csv')
    plot_compact(summary, directory, tables)
    return summary,counts


def plot_compact(summary, directory, tables):
    """Three axes; cell labels are minima and minimum / activity, never sector sums."""
    from matplotlib.patches import Patch
    scenarios=['BAU','ID','NZ'];years=[2030,2035,2040,2045,2050]
    order=[(s,y) for s in scenarios for y in years]
    cmap=plt.get_cmap('Blues').copy();cmap.set_bad('#eeeeee')
    titles={'power':'a   Electricity','industry':'b   Industry','transport':'c   Transport'}
    labels={
        'P_Oil':'Oil-fired power\nPJ/year', 'P_Gas_CCGT':'CCGT (all fuels)\nPJ/year',
        'HHI_BF_BOF':'Blast furnace / BOF\nPJ useful heat/year',
        'HMI_Oil':'Medium-temperature oil heat\nPJ useful heat/year',
        'HHI_H2DRI_EAF':'Hydrogen DRI / EAF\nPJ useful heat/year',
        'PSNG_Road_BEV':'Passenger road BEV\nbillion passenger-km/year',
        'PSNG_Rail_Electric':'Passenger electric rail\nbillion passenger-km/year',
        'FRT_Road_BEV':'Freight road BEV\nbillion tonne-km/year',
        'FRT_Rail_Electric':'Freight electric rail\nbillion tonne-km/year',
        'FRT_Road_H2':'Freight road hydrogen\nbillion tonne-km/year',
    }
    records=[]
    with plt.rc_context({'font.size':9,'pdf.fonttype':42,'svg.fonttype':'none'}):
        fig,axes=plt.subplots(3,1,figsize=(10.8,8.0),gridspec_kw={'height_ratios':[2,3,5]})
        fig.subplots_adjust(left=.255,right=.99,top=.9,bottom=.12,hspace=.75)
        for ax,(sector,group) in zip(axes,GROUPS.items()):
            cells=np.full((len(group),len(order)),np.nan)
            minima=cells.copy()
            for i,(technology,_,unit) in enumerate(group):
                for j,(scenario,year) in enumerate(order):
                    r=summary.loc[(scenario,year,technology)]
                    if not r.Explicit_minimum:continue
                    assert r.National_activity>0
                    ratio=100*r.Minimum_sum/r.National_activity
                    assert -1e-6<=ratio<=100+1e-6
                    cells[i,j]=np.clip(ratio,0,100);minima[i,j]=r.Minimum_sum
                    records.append({'Sector':sector,'Scenario':scenario,'Year':year,'Technology':technology,'Unit':unit,'Minimum':r.Minimum_sum,'National_activity':r.National_activity,'Minimum_fraction_pct':ratio})
            ax.imshow(np.ma.masked_invalid(cells),vmin=0,vmax=100,cmap=cmap,aspect='auto',interpolation='none')
            ax.set_xticks(range(15),[str(y) for _,y in order],fontsize=9)
            ax.set_yticks(range(len(group)),[labels[t] for t,_,_ in group],fontsize=9.5)
            ax.tick_params(axis='both',length=0,pad=5)
            ax.set_title(titles[sector],loc='left',weight='bold',fontsize=12,pad=29)
            for x,scenario in zip([2,7,12],scenarios):ax.text(x,1.035,scenario,transform=ax.get_xaxis_transform(),ha='center',va='bottom',weight='bold',fontsize=10)
            ax.set_xticks(np.arange(-.5,15,1),minor=True)
            ax.set_yticks(np.arange(-.5,len(group),1),minor=True)
            ax.grid(which='minor',color='white',lw=.7);ax.tick_params(which='minor',length=0)
            for x in [4.5,9.5]:ax.axvline(x,color='white',lw=3)
            for spine in ax.spines.values():spine.set_visible(False)
            for i in range(len(group)):
                for j in range(15):
                    if np.isnan(cells[i,j]):
                        ax.text(j,i,'—',ha='center',va='center',color='#888',fontsize=8)
                    else:
                        minimum=format(minima[i,j],'.3g')
                        percentage=format(cells[i,j],'.1f').removesuffix('.0')
                        ax.text(j,i,minimum+'\n'+percentage+'%',ha='center',va='center',fontsize=9,linespacing=1.2,color='white' if cells[i,j]>60 else '#14334c')
        fig.text(.255,.975,'Cell: imposed minimum (top) · minimum / national activity (bottom)',fontsize=10,ha='left')
        handles=[Patch(facecolor=cmap(v/100),label=str(v)+'%') for v in [0,25,50,75,100]]
        handles.append(Patch(facecolor='#eeeeee',label='No explicit minimum'))
        fig.legend(handles=handles,ncol=6,loc='lower center',bbox_to_anchor=(.57,.025),frameon=False,fontsize=9.5,title='Colour: minimum / national activity',title_fontsize=9)
        assert len(fig.axes)==3
        for ext in ['pdf','png']:fig.savefig(directory/('minima_compact.'+ext),dpi=240,bbox_inches='tight',pad_inches=.08)
        plt.close(fig)
    pd.DataFrame(records).to_csv(tables/'minima_compact_values.csv',index=False)

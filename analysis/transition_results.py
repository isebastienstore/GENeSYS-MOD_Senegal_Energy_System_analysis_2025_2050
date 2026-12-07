"""Auditable post-processing of existing Senegal runs; never runs an optimisation.

Activity is recovered by mode from production / OutputActivityRatio (not from
energy use, which includes TimeDepEfficiency). Emissions follow equation E1.
Gross technology investment follows CC1; it is not the discounted objective.
"""
from functools import lru_cache
import numpy as np
import pandas as pd

class Parameters:
    def __init__(self,frame):
        self.frame=frame.copy()
        self.frame['Value']=pd.to_numeric(self.frame.Value,errors='coerce')
        self.conflicts=[]
        self.maps={}
    def mapping(self,sheet,columns):
        cache=(sheet,tuple(columns))
        if cache not in self.maps:
            part=self.frame[self.frame.Sheet.eq(sheet)&self.frame.Complete.eq(True)].copy()
            # The Julia create_daa loop assigns successive rows to the same key.
            for key,group in part.groupby(columns,dropna=False):
                if group.Value.nunique()>1:self.conflicts.append((sheet,str(key)))
            self.maps[cache]={tuple(row[c] for c in columns):float(row.Value) for _,row in part.iterrows()}
        return self.maps[cache]
    @lru_cache(None)
    def regional(self,sheet,scenario,region,technology,mode,year,fuel=None,emission=None):
        cols=['Scenario','Region','Technology']
        vals=[scenario,region,technology]
        if fuel is not None:cols+=['Fuel'];vals+=[fuel]
        if mode is not None:cols+=['Mode_of_operation'];vals+=[float(mode)]
        if emission is not None:cols+=['Emission'];vals+=[emission]
        cols+=['Year'];vals+=[float(year)]
        mapping=self.mapping(sheet,cols)
        # Julia hierarchy: nonzero local -> nonzero Dakar -> nonzero World -> zero.
        for candidate in [region,'Dakar','World']:
            key=tuple(vals[:1]+[candidate]+vals[2:])
            value=mapping.get(key,0.)
            if value!=0:return value
        return 0.

def recover_activity(dispatch,parameters):
    prod=dispatch[(dispatch.Type=='Production')&(dispatch.Unit=='PJ')].copy()
    keys=['Scenario','Year','Region','Sector','Technology','Mode_of_operation']
    prod=prod.groupby(keys+['Fuel'],as_index=False).Value.sum()
    prod['OAR']=[parameters.regional('Par_OutputActivityRatio',r.Scenario,r.Region,r.Technology,r.Mode_of_operation,r.Year,fuel=r.Fuel) for r in prod.itertuples()]
    bad=prod[(prod.OAR<=0)&(prod.Value.abs()>1e-8)]
    if len(bad):raise ValueError(f'{len(bad)} productions have no positive output coefficient')
    prod=prod[prod.OAR>0].copy();prod['Activity']=prod.Value/prod.OAR
    spread=prod.groupby(keys).Activity.agg(['min','max'])
    assert np.allclose(spread['min'],spread['max'],rtol=1e-7,atol=1e-7)
    return prod.drop_duplicates(keys)[keys+['Activity']]

def reconstruct_emissions(activity,parameters,emissions):
    ef=parameters.mapping('Par_EmissionContentPerFuel',['Scenario','Fuel','Emission'])
    iar=parameters.frame[parameters.frame.Sheet.eq('Par_InputActivityRatio')]
    fuels=iar.Fuel.dropna().unique()
    fuels_by_tech=iar.groupby('Technology').Fuel.apply(lambda x:sorted(set(x.dropna()))).to_dict()
    result=[]
    for r in activity.itertuples():
        weighted=0.
        for fuel in fuels_by_tech.get(r.Technology,[]):
            factor=ef.get((r.Scenario,fuel,'CO2'),0.)
            if factor:
                weighted+=factor*parameters.regional('Par_InputActivityRatio',r.Scenario,r.Region,r.Technology,r.Mode_of_operation,r.Year,fuel=fuel)
        ear=parameters.regional('Par_EmissionActivityRatio',r.Scenario,r.Region,r.Technology,r.Mode_of_operation,r.Year,emission='CO2')
        result.append({'Scenario':r.Scenario,'Year':r.Year,'Region':r.Region,'Sector':r.Sector,
                       'Technology':r.Technology,'Mode':r.Mode_of_operation,'Activity':r.Activity,
                       'EF_times_IAR':weighted,'EAR':ear,'Reconstructed_Mt':r.Activity*weighted*ear})
    result=pd.DataFrame(result)
    keys=['Scenario','Year','Region','Technology']
    actual=emissions.groupby(keys).Value.sum().rename('Exported_Mt')
    calc=result.groupby(keys).Reconstructed_Mt.sum()
    check=pd.concat([actual,calc],axis=1).fillna(0)
    check['Difference_Mt']=check.Reconstructed_Mt-check.Exported_Mt
    return result,check

def investments(capacity,exogenous):
    keys=['Scenario','Region','Technology','Year']
    new=capacity[capacity.Type.eq('NewCapacity')].copy()
    assert not new.duplicated(keys).any()
    cc=exogenous[exogenous.Type.eq('Capital Costs')][keys+['Value']]
    assert not cc.duplicated(keys).any()
    new=new.merge(cc,on=keys,how='left',suffixes=('_Capacity','_UnitCost'),validate='one_to_one')
    assert new.Value_UnitCost.notna().all(),'Missing unit capital cost'
    new['GrossInvestment_MEUR']=new.Value_Capacity*new.Value_UnitCost
    return new

def grid_investment(root,parameters,scenarios):
    frames=[]
    cost=parameters.mapping('Par_TradeCapacityGrowthCosts',['Scenario','Region','Region2','Fuel'])
    route=parameters.mapping('Par_TradeRoute',['Scenario','Region','Region2','Fuel','Year'])
    for scenario in scenarios:
        files=list((root/'outputs'/scenario).glob('output_trade_capacity_new_*.csv'));assert len(files)==1
        d=pd.read_csv(files[0]);d=d[(d.Type=='NewCapacity')&(d.Fuel=='Power')].copy();d['Scenario']=scenario
        d['UnitCost_MEUR_per_GW']=[cost.get((scenario,r.Region,r.Region2,r.Fuel),0.) for r in d.itertuples()]
        d['Route']=[route.get((scenario,r.Region,r.Region2,r.Fuel,float(r.Year)),0.) for r in d.itertuples()]
        d['GrossInvestment_MEUR']=d.Value*d.UnitCost_MEUR_per_GW*d.Route
        frames.append(d)
    # Follow the objective's directed accounting: do not halve the two directions.
    return pd.concat(frames,ignore_index=True)

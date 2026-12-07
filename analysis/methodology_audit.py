"""Audit traçable des classeurs fournis, sans optimisation ni modification des entrées.

La lecture applique les coupures indiquées par l’auteur (colonne/ligne vide). Les écarts et
incertitudes de schéma sont exposés. Les valeurs Excel sont les caches enregistrés,
jamais un recalcul implicite des formules. Tous les exports portent une source.
"""
from pathlib import Path
import collections
import hashlib
import json
import re
import zipfile
from xml.etree import ElementTree as ET
import numpy as np
import pandas as pd
import openpyxl
from openpyxl.utils import get_column_letter

SCENARIOS = ('BAU', 'ID', 'NZ')
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
BASE_YEAR = YEARS[0]
FILES = {s: f'input_senegal_base_year_2025_{s}.xlsx' for s in SCENARIOS}
ALIASES = {'Technology Type': 'Technology', 'Value (GW)': 'Value'}


def token(value):
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    if isinstance(value, (int, float, np.number)):
        return float(value)
    return str(value)


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def write(frame, directory, name):
    directory.mkdir(parents=True, exist_ok=True)
    frame.to_csv(directory / f'{name}.csv', index=False)
    return frame


def blank(value):
    """Cellule vide, chaîne vide ou uniquement composée d'espaces."""
    return value is None or (isinstance(value, str) and not value.strip())


def inventory(root, directory):
    """Inventorier chaque feuille ; journaliser cellules et formules avant agrégation."""
    books, inventories, formulas, issues, notes, sets, auxiliary = {}, [], [], [], [], [], []
    excluded_formulas = []
    identical_duplicates = []
    for scenario, filename in FILES.items():
        path = root / 'inputs' / 'v2' / filename
        cached = openpyxl.load_workbook(path, data_only=True, read_only=False)
        original = openpyxl.load_workbook(path, data_only=False, read_only=False)
        tables = {}
        for ws in original:
            cv = cached[ws.title]
            header = [cell.value for cell in ws[1]]
            width = next((i for i, x in enumerate(header) if blank(x)), len(header))
            names = [ALIASES.get(str(x).strip(), str(x).strip()) for x in header[:width]]
            if len(set(names)) != len(names):
                raise ValueError((scenario, ws.title, 'duplicate primary headers'))
            if names != header[:width]:
                issues.append(dict(Scenario=scenario, Sheet=ws.title, ExcelRow=1,
                    Issue='Cleaned header or analytical alias; acceptance by Julia not verified',
                    Detail=dump(header[:width])))
            records = []
            n_aux = 0
            first_blank_row = None
            set_stopped = set()
            for row in ws.iter_rows(min_row=2):
                rownum = row[0].row
                vals = [cv.cell(rownum, j + 1).value for j in range(width)]
                # La coupure verticale porte sur le bloc lu, indépendamment des notes à droite.
                if ws.title != 'Sets' and first_blank_row is None and all(blank(cell.value) for cell in row[:width]):
                    first_blank_row = rownum
                read_row = ws.title == 'Sets' or first_blank_row is None
                if ws.title == 'Sets':
                    for j, val in enumerate(vals):
                        if blank(row[j].value):
                            set_stopped.add(j + 1)
                        if j + 1 not in set_stopped and not blank(val):
                            sets.append(dict(Scenario=scenario, Set=names[j], Value=val,
                                             Source=f'{filename}!Sets!{get_column_letter(j+1)}{rownum}'))
                elif read_row and any(not blank(cell.value) for cell in row[:width]):
                    record = dict(zip(names, vals))
                    record.update(Scenario=scenario, Sheet=ws.title, ExcelRow=rownum,
                                  Source=f'inputs/v2/{filename}!{ws.title}!A{rownum}:{get_column_letter(width)}{rownum}')
                    record['RawKey'] = dump({k: token(v) for k,v in zip(names, vals) if k != 'Value'})
                    for k in names:
                        if k != 'Value' and isinstance(record[k], str):
                            if record[k] != record[k].strip():
                                issues.append(dict(Scenario=scenario, Sheet=ws.title, ExcelRow=rownum,
                                    Issue='Whitespace in a key; analytical cleaning only', Detail=f'{k}={record[k]!r}'))
                            record[k] = record[k].strip()
                    key = {k: token(record[k]) for k in names if k != 'Value'}
                    record['Key'] = dump(key)
                    missing = [k for k in names if record[k] is None]
                    record['Complete'] = not missing
                    if 'Value' in names and record['Value'] is not None:
                        numeric = pd.to_numeric(pd.Series([record['Value']]), errors='coerce').iloc[0]
                        if pd.isna(numeric):
                            issues.append(dict(Scenario=scenario, Sheet=ws.title, ExcelRow=rownum,
                                Issue='Non-numeric parameter value; retained for audit', Detail=repr(record['Value'])))
                    if missing:
                        issues.append(dict(Scenario=scenario, Sheet=ws.title, ExcelRow=rownum,
                                           Issue='Incomplete primary row', Detail=', '.join(missing)))
                    records.append(record)
                for cell in row:
                    is_read = cell.column <= width and read_row and not (ws.title == 'Sets' and cell.column in set_stopped)
                    reason = ('After the first empty column' if cell.column > width else
                              'After the first empty set cell' if ws.title == 'Sets' else
                              'After the first empty row of the primary block')
                    if cell.data_type == 'f':
                        formula_record=dict(Scenario=scenario, Sheet=ws.title, Cell=cell.coordinate,
                            Formula=cell.value, Cached=cv[cell.coordinate].value,
                            Primary=is_read,
                            Source=f'inputs/v2/{filename}!{ws.title}!{cell.coordinate}')
                        if is_read:
                            formulas.append(formula_record)
                        else:
                            excluded_formulas.append({**formula_record,'ExclusionReason':reason})
                    if is_read and (cell.comment or cell.hyperlink):
                        notes.append(dict(Scenario=scenario, Sheet=ws.title, Cell=cell.coordinate,
                            Comment=cell.comment.text if cell.comment else None,
                            Hyperlink=cell.hyperlink.target if cell.hyperlink else None))
                    if not is_read and not blank(cell.value):
                        n_aux += 1
                        auxiliary.append(dict(Scenario=scenario, Sheet=ws.title, Cell=cell.coordinate,
                            Content=str(cell.value), Cached=cv[cell.coordinate].value, ExclusionReason=reason))
            frame = pd.DataFrame(records, columns=names + ['Scenario','Sheet','ExcelRow','Source','RawKey','Key','Complete'])
            raw_read_rows = len(frame)
            # Règle confirmée par l'auteur : une répétition identique ne remplace pas la première.
            seen = {}
            keep_indices = []
            for idx, record in frame.iterrows():
                signature = (record.RawKey, dump(token(record.get('Value'))))
                if record.Complete and signature in seen:
                    identical_duplicates.append(dict(Scenario=scenario, Sheet=ws.title,
                        ExcelRow=record.ExcelRow, Source=record.Source,
                        FirstSource=seen[signature], Value=record.get('Value'),
                        Reason='Same raw key and value: first occurrence retained'))
                else:
                    keep_indices.append(idx)
                    if record.Complete:
                        seen[signature] = record.Source
            frame = frame.loc[keep_indices].reset_index(drop=True)
            tables[ws.title] = frame
            complete = frame[frame.Complete.eq(True)]
            dup = complete.duplicated('Key', keep=False)
            if dup.any():
                for _, r in complete[dup].iterrows():
                    issues.append(dict(Scenario=scenario, Sheet=ws.title, ExcelRow=r.ExcelRow,
                        Issue='Duplicate primary key; effective value not inferred', Detail=r.Key))
            inventories.append(dict(Scenario=scenario, Sheet=ws.title, PrimaryColumns=dump(header[:width]),
                Rows=len(frame), RawReadRows=raw_read_rows, IdenticalRowsIgnored=raw_read_rows-len(frame), CompleteRows=len(complete), DuplicateKeyRows=int(dup.sum()),
                AuxiliaryCells=n_aux, FirstBlankRow=first_blank_row, ReadColumns=width, Source=f'inputs/v2/{filename}!{ws.title}'))
        books[scenario] = tables
        cached.close(); original.close()
    ignored_rows={(r['Scenario'],r['Sheet'],r['ExcelRow']) for r in identical_duplicates}
    retained_formulas=[]
    for record in formulas:
        rownum=int(re.search(r'[0-9]+$',record['Cell']).group())
        if (record['Scenario'],record['Sheet'],rownum) in ignored_rows:
            excluded_formulas.append({**record,'Primary':False,'ExclusionReason':'Duplicate key and value; first occurrence retained'})
        else:
            retained_formulas.append(record)
    formulas=retained_formulas
    write(pd.concat([f for b in books.values() for f in b.values() if not f.empty], ignore_index=True), directory, 'primary_values')
    duplicate_groups=[]
    for scenario,tables in books.items():
        for sheet,frame in tables.items():
            complete=frame[frame.Complete.eq(True)]
            repeated=complete[complete.duplicated('Key',keep=False)]
            if not repeated.empty:
                unique_values=repeated.groupby('Key').Value.nunique(dropna=False)
                duplicate_groups.append(dict(Scenario=scenario,Sheet=sheet,DuplicateRows=len(repeated),
                    DuplicateKeys=len(unique_values),ConflictingKeys=int(unique_values.gt(1).sum())))
    outputs = dict(duplicate_key_summary=pd.DataFrame(duplicate_groups), inventory=pd.DataFrame(inventories), formulas=pd.DataFrame(formulas),
                   identical_duplicates=pd.DataFrame(identical_duplicates), excluded_formulas=pd.DataFrame(excluded_formulas), issues=pd.DataFrame(issues), source_notes=pd.DataFrame(notes),
                   sets=pd.DataFrame(sets), auxiliary=pd.DataFrame(auxiliary))
    for name, frame in outputs.items():
        write(frame, directory, name)
    return books, outputs


def table(books, sheet, scenarios=SCENARIOS):
    frames = [books[s][sheet].loc[lambda d: d.Complete.eq(True)].copy()
              for s in scenarios if sheet in books[s]]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def compare(books, directory):
    """Comparer les multiensembles : pas de fusion plusieurs-à-plusieurs des doublons."""
    overview, details = [], []
    sheets = sorted(set.union(*(set(x) for x in books.values())) - {'Sets'})
    for sheet in sheets:
        signatures = {}
        raw_signatures = {}
        for scenario in SCENARIOS:
            f = table(books, sheet, (scenario,))
            signatures[scenario] = collections.Counter((r.Key, dump(token(r.Value))) for r in f.itertuples()) if 'Value' in f else collections.Counter()
            raw_signatures[scenario] = collections.Counter((r.RawKey, dump(token(r.Value))) for r in f.itertuples()) if 'Value' in f else collections.Counter()
        same = signatures['BAU'] == signatures['ID'] == signatures['NZ']
        same_raw = raw_signatures['BAU'] == raw_signatures['ID'] == raw_signatures['NZ']
        overview.append(dict(Sheet=sheet, CommonNormalized=same, CommonRaw=same_raw,
                             **{s: sum(signatures[s].values()) for s in SCENARIOS}))
        keys = set.union(*(set(k for k,v in sig) for sig in signatures.values()))
        for key in sorted(keys):
            values = {s: sorted([(v,n) for (k,v),n in signatures[s].items() if k == key]) for s in SCENARIOS}
            if not (values['BAU'] == values['ID'] == values['NZ']):
                details.append(dict(Sheet=sheet, Key=key, **{s:dump(v) for s,v in values.items()}))
    return write(pd.DataFrame(overview), directory, 'common_vs_scenario'), write(pd.DataFrame(details), directory, 'scenario_differences')


def demand_audit(books, directory):
    d = table(books, 'Par_SpecifiedAnnualDemand')
    assert not d.duplicated(['Scenario','Region','Fuel','Year']).any(), 'Ambiguous demand: duplicate keys'
    assert pd.to_numeric(d.Value).ge(0).all()
    national = d.groupby(['Scenario','Fuel','Year'], as_index=False).Value.sum(min_count=1)
    panel = national.pivot(index=['Fuel','Year'],columns='Scenario',values='Value')
    panel['ScenarioSpread'] = panel.max(axis=1)-panel.min(axis=1)
    write(panel.reset_index(), directory, 'demand_scenario_equality')
    # Pas d'assimilation des catégories absentes à des valeurs observées nulles.
    regions = sorted(d.Region.unique()); fuels = sorted(d.Fuel.unique())
    expected = pd.MultiIndex.from_product([SCENARIOS,regions,fuels,YEARS],names=['Scenario','Region','Fuel','Year'])
    missing = expected.difference(pd.MultiIndex.from_frame(d[['Scenario','Region','Fuel','Year']]))
    write(missing.to_frame(index=False), directory, 'demand_missing_keys')
    share = d.merge(national.rename(columns={'Value':'National'}),on=['Scenario','Fuel','Year'],validate='many_to_one')
    share['RegionalShare'] = share.Value/share.National
    write(share, directory, 'demand_regional_allocation')
    stability = share.groupby(['Scenario','Fuel','Region']).RegionalShare.agg(['min','max']).reset_index()
    stability['Range'] = stability['max']-stability['min']
    write(stability, directory, 'demand_allocation_stability')
    growth = national.sort_values(['Scenario','Fuel','Year']).copy()
    group = growth.groupby(['Scenario','Fuel'])
    growth['PreviousYear'] = group.Year.shift()
    growth['PreviousValue'] = group.Value.shift()
    growth['IntervalYears'] = growth.Year-growth.PreviousYear
    growth['CAGR_pct'] = 100*((growth.Value/growth.PreviousValue)**(1/growth.IntervalYears)-1)
    growth['IncrementPerYear'] = (growth.Value-growth.PreviousValue)/growth.IntervalYears
    write(growth, directory, 'demand_growth_by_fuel')
    heat = national[national.Fuel.str.match('Heat_.*Industrial$')].groupby(['Scenario','Year'],as_index=False).Value.sum(min_count=1)
    heat['Fuel']='Industry_total'
    combined=pd.concat([national,heat],ignore_index=True).sort_values(['Scenario','Fuel','Year'])
    records=[]
    for (scenario,fuel),f in combined.groupby(['Scenario','Fuel']):
        f=f.sort_values('Year'); y=f.Year.to_numpy(float); vals=f.Value.to_numpy(float)
        slope,intercept=np.polyfit(y-y[0],vals,1)
        announced = {'Industry_total':.065,'Mobility_Passenger':.055,'Mobility_Freight':.05}.get(fuel)
        formula = vals[0]*(1+announced)**(y-y[0]) if announced is not None else np.full(len(y),np.nan)
        for idx,(_,row) in enumerate(f.iterrows()):
            prev=vals[idx-1] if idx else np.nan; dt=y[idx]-y[idx-1] if idx else np.nan
            records.append(dict(Scenario=scenario,Fuel=fuel,Year=int(row.Year),Value=row.Value,
                CAGR_pct=100*((row.Value/prev)**(1/dt)-1) if idx else np.nan,
                DeclaredRate=announced,DeclaredFormulaValue=formula[idx],ResidualDeclared=row.Value-formula[idx],
                LinearFitValue=intercept+slope*(row.Year-y[0]),
                ResidualLinearFit=row.Value-(intercept+slope*(row.Year-y[0])),
                Source='Par_SpecifiedAnnualDemand; explicit aggregation, rates documented in main_v2.tex'))
    checks=write(pd.DataFrame(records),directory,'demand_projection_checks')
    return d,national,checks


def calibration_audit(books, annual, capacity, directory):
    base=table(books,'Par_RegionalBaseYearProduction')
    keys=['Scenario','Region','Technology','Fuel','Year']
    assert not base.duplicated(keys).any()
    obs=annual[(annual.Type=='Production')&((~annual.Fuel.str.startswith('Mobility') & annual.Unit.eq('PJ')) | (annual.Fuel.str.startswith('Mobility') & annual.Unit.eq('billion km')))&(annual.Year==BASE_YEAR)].groupby(keys,as_index=False).Value.sum(min_count=1)
    joined=base[keys+['Value','Source']].rename(columns={'Value':'InputTarget'}).merge(
        obs.rename(columns={'Value':'ExportProduction'}),on=keys,how='left',validate='one_to_one')
    joined['Difference']=joined.ExportProduction-joined.InputTarget
    joined['RelativeGap_pct']=100*joined.Difference/joined.InputTarget.replace(0,np.nan)
    write(joined,directory,'calibration_input_output')
    unanchored=obs.merge(base[keys],on=keys,how='left',indicator=True,validate='one_to_one')
    write(unanchored[unanchored._merge=='left_only'],directory,'calibration_output_without_explicit_target')
    residual=table(books,'Par_ResidualCapacity')
    residual=residual[residual.Year==BASE_YEAR]
    k=['Scenario','Region','Technology','Year']
    total=capacity[(capacity.Type=='TotalCapacity')&(capacity.Year==BASE_YEAR)].groupby(k,as_index=False).Value.sum(min_count=1)
    ambiguous = residual.duplicated(k, keep=False)
    write(residual[ambiguous], directory, 'calibration_ambiguous_residual_keys')
    residual = residual[~ambiguous]
    rc=residual[k+['Value','Source']].rename(columns={'Value':'ResidualInput'}).merge(total.rename(columns={'Value':'TotalOutput'}),on=k,how='left',validate='one_to_one')
    rc['TotalMinusResidual']=rc.TotalOutput-rc.ResidualInput
    write(rc,directory,'calibration_residual_capacity')
    slack=table(books,'Par_BaseYearSlack');write(slack,directory,'calibration_slack_inputs')
    return joined


def economic_audit(books, exogenous, directory):
    names=['Par_CapitalCost','Par_FixedCost','Par_VariableCost','Par_CapitalCostStorage',
           'Par_OperationalLife','Par_OperationalLifeStorage','Par_InputActivityRatio',
           'Par_OutputActivityRatio','Par_CapacityToActivityUnit',
           'Par_GeneralDiscountRate','Par_SocialDiscountRate','Par_TechnologyDiscountRate']
    params=pd.concat([table(books,n) for n in names],ignore_index=True)
    write(params,directory,'economic_and_conversion_parameters')
    rates=write(params[params.Sheet.str.contains('DiscountRate')],directory,'explicit_discount_rates')
    # Contrôle des lignes effectivement exportées ; priorité des niveaux World/régional non inventée.
    mapping={'Par_CapitalCost':'Capital Costs','Par_FixedCost':'Fixed Costs','Par_VariableCost':'Variable Costs'}
    records=[]
    lookup={key:group.Value.to_numpy() for key,group in exogenous.groupby(['Scenario','Region','Technology','Year','Type'])}
    for sh,kind in mapping.items():
        f=table(books,sh)
        for row in f.itertuples():
            matches=lookup.get((row.Scenario,row.Region,row.Technology,row.Year,kind),np.array([],dtype=float))
            values=np.unique(matches)
            records.append(dict(Scenario=row.Scenario,Sheet=sh,Region=row.Region,Technology=row.Technology,
                Year=row.Year,InputValue=row.Value,ExportValues=dump(values.tolist()),
                ExactValueFound=bool(np.isclose(values,pd.to_numeric(row.Value,errors='coerce'),rtol=1e-9,atol=1e-10).any()),
                Matches=len(matches),
                MatchStatus=('non-numeric value' if pd.isna(pd.to_numeric(row.Value,errors='coerce')) else
                    'key absent from this export' if not len(matches) else
                    'value found' if np.isclose(values,pd.to_numeric(row.Value,errors='coerce'),rtol=1e-9,atol=1e-10).any() else 'different value to review'),
                Source=row.Source))
    matched=write(pd.DataFrame(records),directory,'cost_input_export_match')
    variable=table(books,'Par_VariableCost')
    gas=variable[variable.Technology.str.contains('Gas|Import|Oil|Coal|Biomass',case=False,regex=True)]
    write(gas,directory,'fuel_supply_cost_parameters')
    return params,matched


def hourly_audit(root, regions, directory):
    path=root/'inputs/v2/Hourly_Data_Senegal_v5.xlsx'
    wb=openpyxl.load_workbook(path,data_only=True,read_only=True)
    inventory_rows=[]; stats=[]; invalid=[]; frames={}
    for ws in wb:
        rows=iter(ws.values);header=next(rows)
        width=next((i for i,x in enumerate(header) if blank(x)),len(header))
        region_cols={i:str(x).strip() for i,x in enumerate(header[:width]) if x is not None and str(x).strip() in regions}
        valid=[];rejected=0;first_blank_row=None
        for excelrow,row in enumerate(rows,2):
            hour=row[0]
            if first_blank_row is None and all(blank(x) for x in row[:width]):
                first_blank_row=excelrow
            if first_blank_row is not None:
                if any(not blank(x) for x in row):
                    rejected+=1
                    invalid.append(dict(Sheet=ws.title,ExcelRow=excelrow,Hour=str(hour),Reason='After the first empty row; excluded from reading'))
                continue
            if isinstance(hour,(int,float)) and float(hour).is_integer() and 1<=hour<=8760:
                valid.append({'Hour':int(hour),**{r:row[i] for i,r in region_cols.items()}})
            elif any(x is not None for x in row):
                rejected+=1;invalid.append(dict(Sheet=ws.title,ExcelRow=excelrow,Hour=str(hour),Reason='Outside hourly index 1..8760; row excluded'))
        f=pd.DataFrame(valid).set_index('Hour');frames[ws.title]=f
        inventory_rows.append(dict(Sheet=ws.title,Rows=len(f),DistinctHours=f.index.nunique(),MissingHours=8760-f.index.nunique(),
            DuplicateHours=int(f.index.duplicated().sum()),FirstBlankRow=first_blank_row,ReadColumns=width,AuxiliaryColumns=len(header)-1-len(region_cols),RejectedRows=rejected,
            Source=f'inputs/v2/{path.name}!{ws.title}'))
        for r in f:
            v=pd.to_numeric(f[r],errors='coerce')
            stats.append(dict(Sheet=ws.title,Region=r,Count=v.count(),Missing=int(v.isna().sum()),
                Min=v.min(),Max=v.max(),Mean=v.mean(),Sum=v.sum(min_count=1),ZeroHours=int(v.eq(0).sum()),
                NegativeHours=int(v.lt(0).sum()),AboveOne=int(v.gt(1).sum()),
                Source=f'inputs/v2/{path.name}!{ws.title}!{r}'))
    wb.close()
    with zipfile.ZipFile(path) as archive:
        formula_counts=[]
        namespace={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        for name in archive.namelist():
            if re.fullmatch(r'xl/worksheets/sheet[0-9]+.xml',name):
                xml=ET.fromstring(archive.read(name))
                formula_counts.append(dict(ArchiveSheet=name,FormulaCells=len(xml.findall('.//x:f',namespace)),Source=f'inputs/v2/{path.name}::{name}'))
    write(pd.DataFrame(formula_counts),directory,'hourly_formula_inventory')
    inv=write(pd.DataFrame(inventory_rows),directory,'hourly_inventory')
    summ=write(pd.DataFrame(stats),directory,'hourly_statistics')
    write(pd.DataFrame(invalid),directory,'hourly_rejected_rows')
    # Normalisation analytique seulement : elle ne reproduit pas la réduction temporelle du modèle.
    profile=[]
    for name in ['TS_LOAD','TS_HEAT_HIGH','TS_MOBILITY_PSNG']:
        for region in frames[name]:
            vals=pd.to_numeric(frames[name][region],errors='coerce')
            if vals.notna().all() and vals.sum()>0 and not frames[name].index.duplicated().any():
                p=vals/vals.sum()
                profile.append(dict(Sheet=name,Region=region,RawSum=vals.sum(),NormalizedSum=p.sum(),PeakShare=p.max(),
                    Interpretation='Profile normalized for audit; effective application and Julia weighting to be confirmed'))
    write(pd.DataFrame(profile),directory,'hourly_profile_normalization')
    return inv,summ,frames


def constraints(books, directory):
    names=[n for n in books['BAU'] if any(x in n for x in ['Limit','Min','Max','Modal','REMin','SelfSuff','Reserve','Ramping','Growth'])]
    names+=['Par_AnnualEmissionLimit','Par_ResidualCapacity','Par_RegionalBaseYearProduction']
    matrix=pd.concat([table(books,n) for n in sorted(set(names))],ignore_index=True)
    write(matrix,directory,'constraint_matrix')
    # Les modalités parent/enfant ne sont pas additionnables entre elles.
    modal=table(books,'Par_ModalSplitByFuel')
    modal['Hierarchy']=np.where(modal.ModalType.str.match(r'^MT_PSNG_(AIR|RAIL|ROAD)$|^MT_FRT_(ROAD|RAIL|SHIP)$'),'parent','other_or_child')
    write(modal,directory,'modal_constraints_hierarchy')
    return matrix


def emission_audit(books, emissions, annual, directory):
    factors=table(books,'Par_EmissionContentPerFuel')
    activity=table(books,'Par_EmissionActivityRatio')
    write(factors,directory,'emission_fuel_factors');write(activity,directory,'emission_activity_factors')
    caps=table(books,'Par_AnnualEmissionLimit')
    totals=emissions.groupby(['Scenario','Emission','Year'],as_index=False).Value.sum(min_count=1)
    c=caps[['Scenario','Emission','Year','Value','Source']].rename(columns={'Value':'Cap'}).merge(totals.rename(columns={'Value':'ExportedEmissions'}),on=['Scenario','Emission','Year'],how='left',validate='one_to_one')
    c['Slack']=c.Cap-c.ExportedEmissions
    c['Status']=np.select([c.ExportedEmissions.isna(),c.Slack.lt(-1e-6),c.Slack.abs().le(1e-6)],['not verifiable: export absent','negative slack to review','bound reached within 1e-6'],default='positive slack')
    write(c,directory,'emission_caps_status')
    # Cette table n'est PAS une reconstruction des émissions : EAR, capture et périmètre requis.
    used=annual[(annual.Type=='Use')&(annual.Unit=='PJ')].copy()
    used=used.merge(factors[['Scenario','Fuel','Emission','Value']].rename(columns={'Value':'FuelFactor'}),on=['Scenario','Fuel'],how='inner',validate='many_to_one')
    write(used.groupby(['Scenario','Year','Sector','Fuel','Emission','FuelFactor'],as_index=False).Value.sum(min_count=1),directory,'emitting_fuel_use_diagnostic')
    return c


def reviewer_coverage(directory):
    rows=[
    ('R1.1 / R2.6','Cible, périmètre, unités, NZ 2050','emission_caps_status ; emission_fuel_factors ; emission_activity_factors','NZ 2050 absent : zéro non inféré ; chargeur et comptabilité à confirmer'),
    ('R1.2 / R2.7','Dénominateurs et parts','indicator_contract ; contrôles existants des parts','Calculs de post-traitement, pas attribution causale'),
    ('R1.3 / R2.1','Contraintes et choix endogènes','common_vs_scenario ; scenario_differences ; constraint_matrix','Lignes Excel ≠ contraintes actives ; espaces et défauts de chargement non vérifiés'),
    ('R1.4 / R2.2','Coûts, gaz, actualisation, investissements','economic_and_conversion_parameters ; cost_input_export_match ; fuel_supply_cost_parameters','Taux explicites vides ; comptabilité de l’objectif et infrastructure à documenter ; pas de sensibilité'),
    ('R1.5 / R2.6','Émissions directes vs cycle de vie, biomasse','emission_fuel_factors ; emission_activity_factors','Coefficient carburant non suffisant pour l’émission effective ; pas d’ACV'),
    ('R2.3','Demandes, formules, taux, régionalisation','demand_projection_checks ; demand_regional_allocation ; formulas','Pas de séries historiques/PIB sources livrées ; pas de sensibilité'),
    ('R2.4','Profils, stockage, résolution','hourly_inventory ; hourly_statistics ; hourly_profile_normalization','8760 entrées ≠ chronologie exécutée ; réduction, réserves et rampes nécessitent configuration'),
    ('R2.5','Réseau, OMVS, échanges','constraint_matrix ; inventaire des tables de commerce','Localisation et convention OMVS non prouvées par les seules cellules'),
    ('R2.7','Cohérence numérique','Tables du notebook résultats ; contrôles de contrat','Pas de mise à zéro des lignes manquantes'),
    ('R2.8','ERA5, profils, potentiels, déploiement','hourly_statistics ; constraint_matrix ; source_notes','Année météo/correction de biais non retrouvées ; profils auxiliaires exclus'),
    ('R2.9','Calibration, paramètres, reproductibilité','calibration_input_output ; calibration_residual_capacity ; inventory ; manifest','Cibles de calibration ne sont pas observations indépendantes ; code/version et DOI non établis'),
    ('R2.10','Gaz inutilisé, fin d’horizon, comparaison','constraint_matrix ; operational lives ; contrats des indicateurs','Cohortes/valeurs terminales et comparaison externe à compléter sans simulation'),
    ]
    return write(pd.DataFrame(rows,columns=['Reviewer','Question','Evidence','RemainingLimit']),directory,'reviewer_coverage')


def indicator_contract(directory):
    rows=[
    ('Production électrique','Σ Production, Fuel=Power, Sector=Power, Unit=PJ','PJ/an','Décharge du stockage et production de ressources exclues ; imports traités séparément'),
    ('Part PV/éolien/renouvelable','Production du groupe / production électrique hors stockage × 100','%','Même scénario/année ; tags renouvelables du modèle à distinguer du regroupement du graphique'),
    ('Demande industrielle','Σ Heat_*_Industrial de Par_SpecifiedAnnualDemand','PJ de chaleur utile/an','Catégorie absente ≠ valeur observée nulle ; pas énergie des combustibles'),
    ('Part du transport','Activité de la technologie / activité du même service × 100','% Gpkm ou Gtkm','Ne pas sommer passagers et fret ; énergie finale dans un indicateur séparé'),
    ('Émissions','Σ Value, Emission=CO2, même scénario/année','Mt selon guide local','Année non exportée = non vérifiée ; aucune ACV ni conversion arbitraire en CO2-éq'),
    ('Coût relatif','100 × (objectif scénario / objectif BAU − 1)','%','Comparaison conditionnelle de trajectoires ; unités absolues et comptabilité à confirmer ; pas coût propre du plafond'),
    ('Capacité','Σ Type=TotalCapacity au périmètre choisi','Unité exportée','Ne pas ajouter NewCapacity et ResidualCapacity à TotalCapacity'),
    ('Facteur de charge du profil','Moyenne des 8760 valeurs régionales valides','fraction','Seulement profils de disponibilité ; pas TS_LOAD ; profil suspect non validé automatiquement'),
    ('Facteur réalisé','Production PJ / (GW disponibles × 31.536)','fraction','Un an de disponibilité équivalente ; unités/capacité/écrêtement à vérifier'),
    ('Durée du stockage','Capacité énergétique GWh / puissance GW','h','Impossible si énergie absente ou si périmètres différents'),
    ('Investissement','Σ NewCapacity × coût unitaire correspondant','Unité monétaire documentée','Calcul indicatif sans pondération/actualisation terminale complète ; ne pas l’assimiler à l’objectif'),
    ('Écart au plafond','Cap − émissions exportées','Mt','Tolérance analytique 1e-6 pour le rapprochement, distincte de la tolérance solveur'),
    ]
    return write(pd.DataFrame(rows,columns=['Indicator','FormulaFilter','Unit','Interpretation']),directory,'indicator_contract')


def manifest(root, directory):
    files=list((root/'inputs/v2').glob('*.xlsx'))+list((root/'outputs').glob('*/*.log'))
    files+=list((root/'outputs').glob('*/*exogenous_costs*.csv'))
    files+=list((root/'outputs').glob('*/*technology_costs_detailed*.csv'))
    # Supplementary local documents are not part of the portable data export.
    files += [root/n for n in ['GENeSYS_MOD_Input_Data_Guide.pdf','GENeSYS_MOD_Hourly_Data_Guide.pdf','main_v2.tex'] if (root/n).is_file()]
    rows=[]
    for path in sorted(files):
        rows.append(dict(File=str(path.relative_to(root)),Bytes=path.stat().st_size,SHA256=hashlib.sha256(path.read_bytes()).hexdigest()))
    return write(pd.DataFrame(rows),directory,'manifest')


def conversion_audit(books, directory):
    """Rapports sortie/entrée seulement pour une conversion explicite univoque."""
    inputs=table(books,'Par_InputActivityRatio')
    outputs=table(books,'Par_OutputActivityRatio')
    keys=['Scenario','Region','Technology','Mode_of_operation','Year']
    counts=inputs.groupby(keys).size().rename('InputRows').to_frame().join(
        outputs.groupby(keys).size().rename('OutputRows'),how='outer').reset_index()
    write(counts,directory,'conversion_structure')
    single=counts[(counts.InputRows==1)&(counts.OutputRows==1)][keys]
    selected_inputs=inputs.merge(single,on=keys,validate='many_to_one')
    selected_outputs=outputs.merge(single,on=keys,validate='many_to_one')
    left=single.merge(selected_inputs[keys+['Fuel','Value','Source']],on=keys,validate='one_to_one')
    ratios=left.merge(selected_outputs[keys+['Fuel','Value','Source']],on=keys,suffixes=('_in','_out'),validate='one_to_one')
    ratios['OutputPerInput']=pd.to_numeric(ratios.Value_out,errors='coerce')/pd.to_numeric(ratios.Value_in,errors='coerce').replace(0,np.nan)
    energy=lambda s:s.isin(['Power','Oil','Hardcoal','Lignite','Gas_Natural','Gas_Bio','Gas_Synth','Biomass','H2','Biofuel'])|s.str.startswith('Heat_')
    ratios['Interpretation']=np.where(energy(ratios.Fuel_in)&energy(ratios.Fuel_out),
        'Energy output/input ratio; may be COP, not efficiency bounded by 1',
        'Service/material conversion; not energy efficiency')
    return write(ratios,directory,'conversion_ratios_unambiguous')


def source_lineage(directory):
    rows=[
    ('Demande électrique annuelle','SENELEC et tendance 2015–2024 annoncées dans main.tex','Par_SpecifiedAnnualDemand ; formules/cache ; séries identiques BAU/ID/NZ','Somme régionale ; croissance implicite ; diagnostic de linéarité','Historique brut et script d’extrapolation non livrés'),
    ('Chaleur industrielle','Projections de développement annoncées dans main.tex','Trois niveaux Heat_*_Industrial ; haute température présente à partir de 2025','Somme des lignes explicites ; taux par niveau et total','Source des niveaux initiaux, justification PIB et apparition haute température non reconstituées'),
    ('Mobilité','IEA/Tan et taux documentés dans main_v2.tex','Mobility_Passenger et Mobility_Freight par région/année','Taux composés et parts régionales','Séries initiales et calculs des proxys à retrouver'),
    ('Allocation régionale','Population, PIB et infrastructures annoncés dans main.tex','Valeurs régionales explicites et formules encore présentes','Parts par service/année et variation des parts','Poids sources et opérations antérieures aux classeurs manquants'),
    ('Profils de demande','SENELEC/profils stylisés annoncés ; guide horaire local','TS_LOAD ; TS_HEAT_HIGH ; TS_MOBILITY_PSNG','Index, couverture, distribution et normalisation analytique','Construction des profils et réduction Julia non reconstituées'),
    ('Ressources renouvelables','ERA5/ATLITE annoncés ; guide horaire local','Profils régionaux et colonnes auxiliaires de centrales','Statistiques des 8760 valeurs ; unités et normalisations à vérifier','Année météo, paramètres ATLITE et correction de biais non établis'),
    ('Coûts et conversions','Bases internationales annoncées ; guide des entrées local','CapitalCost/FixedCost/VariableCost ; ratios ; durées de vie','Formules et trajectoires ; rapprochement export ; ratios univoques','Année monétaire, localisation, gaz/infrastructures et actualisation effective à documenter'),
    ('Calibration','SENELEC/IEA annoncés ; image de calibration du manuscrit','Cibles régionales 2022, marges et parc résiduel','Rapprochement aux sorties ; clés absentes/dupliquées conservées','Observations indépendantes et éventuel ajustement manuel amont non livrés'),
    ('Scénarios','Stratégies nationales annoncées dans main.tex','Toutes les bornes/parts/plafonds explicites et différences par clé','Comparaison brute/nettoyée ; pas de défaut inventé','Chargeur et activation effective des options à confirmer'),
    ('Périmètre carbone','Guide des entrées et main.tex','Set CO2 ; contenus des combustibles ; ratios ; exports','Rapprochement plafonds/émissions ; absence explicite NZ2050','Comptabilité effective capture/procédés, omissions d’export et neutralité non déduites'),
    ]
    return write(pd.DataFrame(rows,columns=['Element','DeclaredSource','AvailableEvidence','AuditedTransformation','RemainingGap']),directory,'source_to_indicator_lineage')


def referential_audit(books, sets, directory):
    rows=[]
    dimensions=['Region','Region2','Technology','Storage','Fuel','Emission','ModalType','Sector','Year','Mode_of_operation']
    for scenario, tables in books.items():
        for sheet, frame in tables.items():
            if sheet=='Sets' or frame.empty:
                continue
            for dim in dimensions:
                if dim not in frame:
                    continue
                allowed=set(sets[(sets.Scenario==scenario)&(sets.Set==dim)].Value.map(lambda x:token(x.strip() if isinstance(x,str) else x)))
                for value in frame[dim].dropna().unique():
                    if token(value) not in allowed:
                        hit=frame[frame[dim]==value]
                        rows.append(dict(Scenario=scenario,Sheet=sheet,Dimension=dim,Value=value,Rows=len(hit),
                            SourceExamples=' ; '.join(hit.Source.head(3)),
                            Interpretation='Key outside the supplied set; loader behavior not inferred'))
    return write(pd.DataFrame(rows,columns=['Scenario','Sheet','Dimension','Value','Rows','SourceExamples','Interpretation']),directory,'keys_outside_sets')

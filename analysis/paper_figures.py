"""Publication figures at manuscript width, from the notebook's reviewed tables."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon, Circle, Wedge
from matplotlib.colors import Normalize
from matplotlib import patheffects

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "analysis/tables/paper"
OUT = ROOT / "analysis/figures/paper"
OUT.mkdir(parents=True,exist_ok=True)
YEARS = np.arange(2025, 2051, 5)
SCENARIOS = ["BAU", "ID", "NZ"]
spec = {s["id"]: s["colors"] for s in json.loads((ROOT/"analysis/paper_assets/palettes.json").read_text())}
geo = json.loads((ROOT/"analysis/paper_assets/geography.json").read_text())
plt.rcParams.update({"font.size":10.2,"axes.titlesize":13,"axes.titleweight":"bold","legend.fontsize":9.5,
                     "axes.spines.top":False,"axes.spines.right":False,"svg.fonttype":"none","pdf.fonttype":42})
def read(name):
    return pd.read_csv(DATA/(name+".csv"))
def save(fig,name):
    for ext in ("pdf","png"):
        fig.savefig(OUT/(name+"."+ext),dpi=300,bbox_inches="tight",pad_inches=.05)
    plt.close(fig)
def layout(heights):
    fig=plt.figure(figsize=(7.4,sum(heights)),layout="constrained")
    return fig,fig.add_gridspec(len(heights),3,height_ratios=heights)
def panels(fig,grid,row,heading=True):
    axes=[]
    for j,sc in enumerate(SCENARIOS):
        ax=fig.add_subplot(grid[row,j],sharey=axes[0] if axes else None)
        axes.append(ax)
        if heading: ax.set_title(sc)
        ax.tick_params(axis="y",labelleft=j==0)
        ax.grid(axis="y",alpha=.2);ax.set_axisbelow(True)
    return axes
def key(fig,gs,colors,ncol=4,labels=None):
    ax=fig.add_subplot(gs);ax.axis("off")
    handles=[Patch(facecolor=v,edgecolor="#555",linewidth=.3,label=(labels or {}).get(k,k)) for k,v in colors.items()]
    ax.legend(handles=handles,ncol=ncol,frameon=False,loc="center",columnspacing=1,handlelength=1.1,handletextpad=.4)
def stack(ax,df,order,colors,style="bar",sign=1):
    assert set(df.loc[df.value.abs()>1e-7,"series"]) <= set(order), "Unmapped plotted series"
    table=df.pivot_table(index="x",columns="series",values="value",aggfunc="sum").reindex(index=YEARS,columns=order).fillna(0)*sign
    if style=="area": ax.stackplot(YEARS,table.to_numpy().T,colors=[colors[s] for s in order],linewidth=.35,edgecolor="#444")
    else:
        pos=np.zeros(len(YEARS));neg=pos.copy()
        for s,v in table.items():
            ax.bar(YEARS,v,bottom=np.where(v>=0,pos,neg),width=3.7,color=colors[s],edgecolor="#555",linewidth=.25)
            pos+=v.clip(lower=0);neg+=v.clip(upper=0)
    ax.set_xticks(YEARS,YEARS,rotation=90);ax.axhline(0,color="#555",lw=.6)
def used(colors,df):
    present=set(df.loc[df.value.abs()>1e-7,"series"])
    return {k:v for k,v in colors.items() if k in present}
def annual(name,df,colors,ylabel,ncol=3,labels=None,zero=False):
    colors=used(colors,df)
    assert set(df.loc[df.value.abs()>1e-7,"series"]) <= set(colors), "Missing palette series"
    fig,gs=layout([2.45,.25+.22*np.ceil(len(colors)/ncol)])
    axes=panels(fig,gs,0)
    for ax,sc in zip(axes,SCENARIOS):
        stack(ax,df[df.panel==sc],list(colors),colors)
        if zero and sc=="NZ":ax.plot(2050,0,"ko",ms=4,clip_on=False);ax.annotate("0 Mt",(2050,0),xytext=(-4,6),textcoords="offset points",ha="center")
    axes[0].set_ylabel(ylabel);key(fig,gs[1,:],colors,ncol,labels);save(fig,name)

electric=read("01_power_generation_use")
pc=spec["01_power_generation_use"]
pc.update({"Gas": "#E54213", "Biogas": "#709C28", "Synthetic gas": "#00A0A0", "Coal[Hardcoal]": "#754937", "Storage[Charge]": "#9170aa", "Storage[Discharge]": "#ae7bcc", "Powerfuel": "#bc80bd", "Demand[Other]": "#999999"})
names={"Demand[Final]":"Demand[Final]","Demand[Industry]":"Demand[Industry]","Demand[Transport]":"Demand[Transport]","Gas turbines":"Gas turbines","Oil":"Oil","Hardcoal":"Coal[Hardcoal]"}
annual("bilan_electrique",electric,pc,"Electricity (PJ)",4,names)
gas=read("paper_gas_hydrogen")
gc={"Gas[Local]":"#F96B9C","Gas[Net imports]":"#E671B3","Electrolysis":"#26C6DA","Gas[Power]":"#B10E3E","Gas[Industry]":"#F15B4C","H2[Industry]":"#7CB342","H2[Transport]":"#176C3A","H2[Transformation]":"#215968","H2[Buildings]":"#B07AA1"}
annual("paper_gas_hydrogen",gas,gc,"Supply / use (PJ)",3)
annual("08_emissions",read("08_emissions"),spec["08_emissions"],"Direct CO₂ (Mt)",3,zero=True)
fuel=spec["04b_industry_fuel"];ic=spec["04a_industrial_heat"];mc=spec["05_transport_activity"]
io=["HMI[Oil]","HLI[Hardcoal]","HMI[Hardcoal]","HLI[Gas]","HMI[Gas]","HMI[Biomass]","HLI[Biomass]","HHI[BF_BOF]","HHI[DRI_EAF]","HHI[Bio_BF_BOF]","HLI[Power]","HMI[Power]","HHI[Power]","HHI[H2DRI_EAF]","HLI[H2]"]
heat=read("04a_industrial_heat");indfuel=read("04b_industry_fuel")
fig,gs=layout([2.0,1.05,1.85,.52])
for row,df,order,colors,sign,label in [(0,heat,io,ic,1,"Useful heat (PJ)"),(2,indfuel,list(fuel)[::-1],fuel,-1,"Energy inputs (PJ)")]:
    axes=panels(fig,gs,row,row==0)
    for ax,sc in zip(axes,SCENARIOS):
        stack(ax,df[df.panel==sc],order,colors,"area",sign)
        if row==0:ax.tick_params(labelbottom=False)
    axes[0].set_ylabel(label)
    key(fig,gs[row+1,:],used({s:colors[s] for s in order[::-1]},df),4)
save(fig,"paper_industry_combined")
mob=read("05_transport_activity");tf=read("06_transport_fuel")
po=["Road[ICE]","Road[PHEV]","Rail[Conv]","Road[BEV]","Rail[Electric]","Air[Conv]"]
fr=["Road[ICE]","Road[PHEV]","Rail[Conv]","Ship[Conv]","Road[BEV]","Rail[Electric]","Ship[Bio]","Road[H2]"]
fig,gs=layout([1.75,1.55,.78,1.55,.45])
for row,(kind,order) in enumerate([("Passenger",po),("Freight",fr)]):
    axes=panels(fig,gs,row,row==0)
    for ax,sc in zip(axes,SCENARIOS):
        stack(ax,mob[mob.panel==kind+" · "+sc],order,mc);ax.set_ylim(0,100);ax.tick_params(labelbottom=False)
    axes[0].set_ylabel(kind+" share (%)")
key(fig,gs[2,:],{s:mc[s] for s in dict.fromkeys(po[::-1]+fr[::-1])},4)
axes=panels(fig,gs,3,False);fc=used(fuel,tf)
for ax,sc in zip(axes,SCENARIOS):stack(ax,tf[tf.panel==sc],list(fc),fc,"area")
axes[0].set_ylabel("Energy input (PJ)");key(fig,gs[4,:],fc,4);save(fig,"paper_transport_combined")

k=read("paper_gross_capex_technology");k=k.groupby(["PathwayScenario","Year","Technology"],as_index=False).Gross_capex_model_units.sum()
top=k.groupby("Technology").Gross_capex_model_units.sum().nlargest(10).index
k["series"]=k.Technology.where(k.Technology.isin(top),"Other")
k=k.assign(panel=k.PathwayScenario.str.split("_").str[0],x=k.Year,value=k.Gross_capex_model_units/1000)
cc={"PSNG_Road_BEV":mc["Road[BEV]"],"PSNG_Road_ICE":mc["Road[ICE]"],"PSNG_Rail_Conv":mc["Rail[Conv]"],"PSNG_Rail_Electric":mc["Rail[Electric]"],"RES_PV_Utility_Opt":"#E7C830","PSNG_Road_PHEV":mc["Road[PHEV]"],"RES_Wind_Onshore_Opt":"#428593","RES_PV_Utility_Avg":"#FFF19D","PSNG_Air_Conv":mc["Air[Conv]"],"P_Gas_CCGT":"#E54213","Other":"#aaa"}
labels=dict(zip(cc,["Passenger road · BEV","Passenger road · ICE","Conventional rail","Electric rail","Utility PV · optimal","Passenger road · PHEV","Onshore wind · optimal","Utility PV · average","Conventional air","Gas CCGT","Other technologies"]))
assert set(k.series)<=set(cc)
annual("paper_gross_capex_technology",k,cc,"Gross investment (billion EUR 2018)",3,labels)

ts=read("02_timeslice_dispatch_normalized");tc=used(pc,ts)
fig,gs=layout([1.35,1.35,1.55,.75])
axes=[]
for row,sc in enumerate(SCENARIOS):
    ax=fig.add_subplot(gs[row,:],sharey=axes[0] if axes else None);axes.append(ax)
    t=ts[ts.panel==sc].pivot(index="x",columns="series",values="normalized_value").reindex(columns=tc).fillna(0)
    pos=np.zeros(len(t));neg=pos.copy()
    for name,v in t.items():
        ax.bar(np.arange(len(t)),v,bottom=np.where(v>=0,pos,neg),width=.98,color=tc[name])
        pos+=v.clip(lower=0);neg+=v.clip(upper=0)
    ax.set_title(sc,loc="left",pad=1);ax.set_ylabel("p.u.");ax.set_xlim(-1,len(t))
    ix=[0,24,48,72,96,119];ax.set_xticks(ix,t.index[ix]);ax.tick_params(labelbottom=row==2);ax.axhline(-1,color="#555",ls=":",lw=.7)
axes[-1].set_xlabel("Sampled hour of the year");key(fig,gs[-1,:],tc,4,names);save(fig,"02_timeslice_dispatch_normalized")

# Each generation panel and its symbol key use identical map coordinate limits and scale.
shapes=geo["shapes"]; palette={k:pc[k] for k in ["Hydro","PV","Wind","Gas","Biogas","Synthetic gas","Oil","Coal[Hardcoal]"]};maps=read("spatial_generation")
vertices=np.array([xy for shape in shapes for poly in shape["polygons"] for ring in poly for xy in ring])
xmin,ymin=vertices.min(axis=0);xmax,ymax=vertices.max(axis=0)
def borders(ax,fill):
    for shape in shapes:
        for poly in shape["polygons"]:
            for i,ring in enumerate(poly):ax.add_patch(Polygon(ring,facecolor=fill(shape) if i==0 else "white",edgecolor="#999",lw=.45))
    ax.set(xlim=(xmin-20,xmax+8),ylim=(ymax+4,ymin-5),aspect="equal");ax.axis("off")
offset={"Dakar":(-13,19),"Thies":(0,-36),"Diourbel":(18,-5),"LS":(0,-34),"MTKK":(0,41),"FKK":(0,37),"ZS":(12,17)}
def label(ax,shape,text,delta):
    x,y=shape["position"];dx,dy=delta
    ann=ax.annotate(text,(x,y),xytext=(x+dx,y+dy),ha="center",va="center",fontsize=9.7,zorder=6,
                    arrowprops=dict(arrowstyle="-",color="#656565",lw=.45,shrinkA=2,shrinkB=2) if abs(dx)+abs(dy)>15 else None)
    ann.set_path_effects([patheffects.withStroke(linewidth=2,foreground="white")])
def rad(v):return 43*np.sqrt(v/65)
fig,axes=plt.subplots(3,2,figsize=(7.4,8.15));fig.subplots_adjust(left=.085,right=.99,bottom=.15,top=.95,hspace=.05,wspace=.04)
for i,y in enumerate([2030,2040,2050]):
    for j,sc in enumerate(["ID","NZ"]):
        ax=axes[i,j];borders(ax,lambda s:"#F4F4F1");d=maps[(maps.Year==y)&(maps.Scenario==sc)]
        for shape in shapes:
            vol=d[d.Region==shape["region"]].set_index("Technology").Generation_PJ;total=vol.sum();angle=-90
            if total>1e-8:
                for tech,col in palette.items():
                    value=vol.get(tech,0)
                    if value>0:
                        end=angle+360*value/total;ax.add_patch(Wedge(shape["position"],rad(total),angle,end,facecolor=col,ec="none"));angle=end
                ax.add_patch(Circle(shape["position"],rad(total),fill=False,ec="#444",lw=.4))
        for shape in shapes:label(ax,shape,shape["region"].replace("Thies","Thiès"),offset[shape["region"]])
        if i==0:ax.set_title(sc)
        if j==0:ax.text(-.06,.5,str(y),rotation=90,transform=ax.transAxes,fontsize=13,weight="bold",ha="center",va="center")
fig.legend([Patch(color=c) for c in palette.values()],palette.keys(),loc="lower center",ncol=4,frameon=False,bbox_to_anchor=(.5,.077),columnspacing=.8,handlelength=1)
# Convert the map radii into points for an exact printed-size reference.
fig.canvas.draw();pt=(axes[0,0].transData.transform((1,0))[0]-axes[0,0].transData.transform((0,0))[0])*72/fig.dpi
size_ax=fig.add_axes([.05,.007,.9,.066]);size_ax.axis("off")
for x,v in zip([.21,.45,.72],[5,25,60]):
    size_ax.plot(x,.49,marker="o",markersize=2*pt*rad(v),mfc="none",mec="#555",transform=size_ax.transAxes,clip_on=False)
    size_ax.text(x+.078,.49,f"{v} PJ",transform=size_ax.transAxes,va="center",fontsize=10)
save(fig,"production_regionale")
net=read("revised_net_power_imports");norm=Normalize(-70,70);cmap=plt.get_cmap("RdBu_r")
fig,axes=plt.subplots(3,3,figsize=(7.4,6.65));fig.subplots_adjust(left=.075,right=.99,bottom=.13,top=.94,wspace=.06,hspace=.02)
for i,y in enumerate([2030,2040,2050]):
    for j,sc in enumerate(SCENARIOS):
        ax=axes[i,j];vals=net[(net.Year==y)&(net.PathwayScenario==sc+"_"+sc)].set_index("Region").Value
        borders(ax,lambda shape:cmap(norm(vals[shape["region"]])))
        for shape in shapes:
            name=shape["region"];delta={"Dakar":(-8,35),"Diourbel":(30,-6),"Thies":(0,-40),"FKK":(10,24)}.get(name,(0,0))
            if i==0:
                delta={"Dakar":(-8,51),"Diourbel":(38,-13),"Thies":(-3,-58),"FKK":(22,37),"LS":(16,-25)}.get(name,(0,0))
            label(ax,shape,(name.replace("Thies","Thiès")+"\n" if i==0 else "")+format(vals[name],"+.1f"),delta)
        if i==0:ax.set_title(sc)
        if j==0:ax.text(-.06,.5,str(y),transform=ax.transAxes,rotation=90,va="center",ha="center",fontsize=13,weight="bold")
cax=fig.add_axes([.16,.075,.72,.018]);cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax,orientation="horizontal");cb.set_label("Net electricity imports (PJ)");save(fig,"paper_exchange_maps")

# The same electricity use categories underpin both panels. Hydrogen is counted at the electrolyser inlet.
annual_flows=read("output_annual_production_merged")
uses=annual_flows[(annual_flows.Fuel=="Power") & (annual_flows.Type=="Use") &
                  (annual_flows.Sector.isin(["Industry","Transportation"]) | annual_flows.Technology.eq("X_Electrolysis"))].copy()
assert set(uses.Unit)=={"PJ"}
uses["Use"]=uses.Sector.map({"Industry":"Industry","Transportation":"Transport","Transformation":"Electrolysis"})
uses["PJ"]=-uses.Value
uses=uses.groupby(["PathwayScenario","Year","Region","Use"],as_index=False).PJ.sum()
uses.to_csv(OUT/"electricity_by_sector_and_region.csv",index=False)
national=uses.groupby(["PathwayScenario","Year","Use"]).PJ.sum().unstack(fill_value=0)
gap=national.loc["NZ_NZ"]-national.loc["ID_ID"]
local=uses[(uses.Year==2050)&(uses.PathwayScenario=="NZ_NZ")].pivot_table(index="Region",columns="Use",values="PJ",fill_value=0)
categories=["Industry","Transport","Electrolysis"];colors=[pc["Demand[Industry]"],pc["Demand[Transport]"],pc["Electrolysis"]]
fig,gs=layout([2.75,.43]);sub=gs[0,:].subgridspec(1,2,wspace=.15)
for i,(values,title) in enumerate([(gap,"A   National difference, NZ − ID"),(local,"B   Regional use, NZ 2050")]):
    ax=fig.add_subplot(sub[0,i]);values=values[categories].copy();values[values.abs()<1e-7]=0
    values.plot.bar(ax=ax,stacked=True,color=colors,edgecolor="#555",linewidth=.4,legend=False,rot=45,width=.76)
    ax.set(xlabel="",ylabel="Electricity (PJ)");ax.set_title(title,fontsize=11,loc="left")
    ax.axhline(0,color="#666",lw=.6);ax.grid(axis="y",alpha=.2);ax.set_axisbelow(True)
key(fig,gs[1,:],dict(zip(categories,colors)),3);save(fig,"sector_interactions")


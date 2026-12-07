"""English publication figures for industrial heat and transport services.
All tables and definitions are built and checked in analyse_senegal.ipynb.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from power_figures import STYLE,_axes,_finish
LABELS={'Passenger transport':'Passenger transport','Freight transport':'Freight transport','Electric routes':'Electric routes','Biomass heat':'Biomass heat',
 'Gas-fired heat':'Gas-fired heat','Hydrogen heat':'Hydrogen heat',
 'Coal-based routes':'Coal-based routes','Oil-fired heat':'Oil-fired heat',
 'Power':'Electricity','Biomass':'Biomass','Gas_Natural':'Natural gas','Gas_Bio':'Biogas',
 'Gas_Synth':'Synthetic gas','H2':'Hydrogen','Hardcoal':'Coal','Oil':'Oil products',
 'Biofuel':'Biofuels','Powerfuel':'Synthetic fuels','Road[ICE]':'Road: combustion',
 'Road[BEV]':'Road: battery electric','Road[PHEV]':'Road: plug-in hybrid',
 'Road[H2]':'Road: hydrogen','Rail[Conv]':'Rail: combustion',
 'Rail[Electric]':'Rail: electric','Air[Conv]':'Air transport',
 'Ship[Conv]':'Shipping: conventional','Ship[Bio]':'Shipping: biofuel'}
HATCHES={'Ship[Bio]':'///'}
ROUTE_COLORS={'Electric routes':'#ffeb3b','Biomass heat':'#316a00','Gas-fired heat':'#e54213',
              'Hydrogen heat':'#26c6da','Coal-based routes':'#754937','Oil-fired heat':'#272724'}

def _legend(ax,groups,colors,ncol=3):
 ax.axis('off')
 ax.legend(handles=[Patch(facecolor=colors[g],edgecolor='#747b82',linewidth=.3,hatch=HATCHES.get(g),label=LABELS[g]) for g in groups],
           loc='center',ncol=ncol,frameon=False,fontsize=9.2,columnspacing=1.1,handlelength=1.2)

def paired_stacks(rows,titles,orders,colors,scenarios,years,directory,name,percent=False):
 if not percent and name=='fig08_transport_fuel':
  return transport_energy(rows[1],colors,scenarios,years,directory,name)
 with plt.rc_context(STYLE):
  if percent:
   fig,axes=plt.subplots(2,3,figsize=(7.8,5.4),sharex=True,sharey=True)
   active=list(dict.fromkeys(g for order in orders for g in order if any(g in f and f[g].abs().max()>1e-8 for row in rows for f in row.values())))
   for r,tables in enumerate(rows):
    for j,scenario in enumerate(scenarios):
     ax=axes[r,j];frame=tables[scenario];bottom=np.zeros(len(years))
     for g in active:
      v=frame[g].to_numpy() if g in frame else np.zeros(len(years))
      ax.bar(years,v,bottom=bottom,width=2.3,color=colors[g],edgecolor='#747b82' if g in HATCHES else 'white',linewidth=.25,hatch=HATCHES.get(g));bottom+=v
     ax.set_ylim(0,100);_axes(ax)
     if r==0:ax.set_title(scenario,fontweight='bold')
     if j==0:ax.set_ylabel(('Passengers' if r==0 else 'Freight')+' (%)')
     ax.set_xticks(years,[str(y) for y in years],rotation=55,ha='right')
   fig.legend(handles=[Patch(facecolor=colors[g],edgecolor='#747b82',lw=.25,hatch=HATCHES.get(g),label=LABELS[g]) for g in active],
              loc='lower center',bbox_to_anchor=(.54,.005),ncol=3,frameon=False,fontsize=8.7,handlelength=1.1,columnspacing=1.0)
   fig.subplots_adjust(left=.10,right=.98,bottom=.28,top=.91,wspace=.12,hspace=.15)
  else:
   # Useful output above zero and final-energy inputs below zero, on the same axes.
   fig=plt.figure(figsize=(7.8,5.5))
   grid=fig.add_gridspec(4,3,height_ratios=[3.4,.65,.65,.65],left=.10,right=.98,top=.91,bottom=.025,hspace=.12,wspace=.12)
   low=-max(f.sum(axis=1).max() for f in rows[1].values())*1.08
   high=max(f.sum(axis=1).max() for f in rows[0].values())*1.08
   for j,scenario in enumerate(scenarios):
    ax=fig.add_subplot(grid[0,j])
    for sign,tables,order in zip([1,-1],rows,orders):
     frame=tables[scenario];bottom=np.zeros(len(years))
     for g in order:
      v=sign*frame[g].to_numpy() if g in frame else np.zeros(len(years))
      ax.bar(years,v,bottom=bottom,width=2.3,color=colors[g],edgecolor='white',lw=.25);bottom+=v
    ax.axhline(0,color='#65707c',lw=.8);ax.set_ylim(low,high);_axes(ax)
    ax.set_title(scenario,fontweight='bold');ax.set_xticks(years,[str(y) for y in years],rotation=55,ha='right')
    if j==0:ax.set_ylabel('PJ/year')
    else:ax.tick_params(labelleft=False)
   for r,(tables,order) in enumerate(zip(rows,orders),2):
    active=[g for g in order if any(g in f and f[g].abs().max()>1e-8 for f in tables.values())]
    legend=fig.add_subplot(grid[r,:]);_legend(legend,active,colors,ncol=3 if r==2 else 4)
  _finish(fig,directory,name)

def heat_levels(tables,colors,scenarios,directory,name):
 with plt.rc_context(STYLE):
  fig,axes=plt.subplots(1,3,figsize=(7.8,2.9),sharex=True,sharey=True)
  order=list(ROUTE_COLORS)
  for ax,scenario in zip(axes,scenarios):
   f=tables[scenario].reindex(columns=order,fill_value=0);left=np.zeros(3)
   for g in order:
    v=f[g].to_numpy();ax.barh(range(3),v,left=left,color=colors[g],height=.65,edgecolor='white',lw=.25)
    for j,value in enumerate(v):
     if value>=15:ax.text(left[j]+value/2,j,f'{value:.0f}%',ha='center',va='center',fontsize=8.8,
                         color='white' if g in ['Biomass heat','Coal-based routes','Oil-fired heat'] else '#111111')
    left+=v
   ax.set_yticks(range(3),['Low','Medium','High']);ax.invert_yaxis();ax.set_xlim(0,100)
   ax.set_xticks([0,50,100]);ax.set_xlabel('Share (%)');ax.set_title(scenario,fontweight='bold');_axes(ax,horizontal=True)
  active=[g for g in order if any(g in t and t[g].sum()>1e-8 for t in tables.values())]
  fig.legend(handles=[Patch(facecolor=colors[g],edgecolor='#747b82',lw=.25,label=LABELS[g]) for g in active],
             loc='lower center',bbox_to_anchor=(.54,.005),ncol=3,frameon=False,fontsize=8.7,handlelength=1.1)
  fig.subplots_adjust(left=.11,right=.98,top=.84,bottom=.38,wspace=.13)
  _finish(fig,directory,name)

def transport_energy(tables,colors,scenarios,years,directory,name):
 with plt.rc_context(STYLE):
  fig,axes=plt.subplots(1,3,figsize=(7.8,3.65),sharey=True)
  order=['Oil','Power','H2','Biofuel','Powerfuel'];limit=max(t.sum(axis=1).max() for t in tables.values())*1.1
  for ax,scenario in zip(axes,scenarios):
   f=tables[scenario].reindex(index=years,columns=order,fill_value=0);bottom=np.zeros(len(years))
   for g in order:
    v=-f[g].to_numpy();ax.bar(years,v,bottom=bottom,width=2.3,color=colors[g],edgecolor='white',lw=.25);bottom+=v
   ax.set_ylim(-limit,0);ax.axhline(0,color='#65707c',lw=.8);ax.set_title(scenario,fontweight='bold');_axes(ax)
   ax.set_xticks(years,[str(y) for y in years],rotation=55,ha='right')
  axes[0].set_ylabel('Final-energy use (PJ/year)')
  fig.legend(handles=[Patch(facecolor=colors[g],edgecolor='#747b82',lw=.25,label=LABELS[g]) for g in order],
             loc='lower center',bbox_to_anchor=(.54,.005),ncol=3,frameon=False,fontsize=8.7,handlelength=1.1)
  fig.subplots_adjust(left=.11,right=.98,top=.87,bottom=.36,wspace=.12)
  _finish(fig,directory,name)

"""Compact English figures for sector coupling, emissions and economic indicators."""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from power_figures import STYLE,_axes,_finish
SCENARIO_COLORS={'BAU':'#414b57','ID':'#718b35','NZ':'#216477'}

def temperature_evolution(shares,scenarios,years,colors,directory,name):
    from enduse_figures import ROUTE_COLORS,LABELS
    order=list(ROUTE_COLORS)
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(3,3,figsize=(7.8,5.3),sharex=True,sharey=True)
        for i,level in enumerate(['Low','Medium','High']):
            for j,s in enumerate(scenarios):
                ax=axes[i,j];frame=shares.loc[(s,level)].reindex(index=years,columns=order,fill_value=0)
                bottom=np.zeros(len(years))
                for group in order:
                    ax.bar(years,frame[group],bottom=bottom,width=2.7,color=colors[group],edgecolor='white',lw=.2)
                    bottom+=frame[group].to_numpy()
                ax.set_ylim(0,100);ax.set_yticks([0,50,100]);_axes(ax)
                ax.set_xticks([2025,2035,2045,2050],[2025,2035,2045,2050],rotation=55,ha='right')
                if i==0:ax.set_title(s,fontweight='bold')
                if j==0:ax.set_ylabel(level+' (%)')
        active=[g for g in order if g in shares and shares[g].sum()>1e-8]
        fig.legend(handles=[Patch(facecolor=colors[g],edgecolor='#747b82',lw=.25,label=LABELS[g]) for g in active],
                   loc='lower center',bbox_to_anchor=(.54,.005),ncol=3,frameon=False,fontsize=8.6,handlelength=1.1)
        fig.subplots_adjust(left=.10,right=.98,top=.91,bottom=.25,wspace=.12,hspace=.13)
        _finish(fig,directory,name)

def coupling(electricity,hydrogen,scenarios,colors,directory,name):
    labels={'Industry':'Industry','Transport':'Transport','Electrolysis':'Electrolysis'}
    palette={'Industry':colors['Demand[Industry]'],'Transport':colors['Demand[Transport]'],'Electrolysis':colors['Electrolysis']}
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(1,2,figsize=(7.8,3.35))
        for ax,frame,title in zip(axes,[electricity,hydrogen],['a  Electricity for sector coupling','b  Final hydrogen use']):
            bottom=np.zeros(3)
            for col in frame:
                v=frame.reindex(scenarios)[col].to_numpy()
                ax.bar(scenarios,v,bottom=bottom,color=palette[col],edgecolor='white',lw=.3,width=.6)
                bottom+=v
            for i,v in enumerate(bottom):ax.text(i,v+max(bottom)*.025 if max(bottom)>0 else .2,f'{v:.1f}',ha='center',fontsize=9)
            ax.set_ylim(0,max(max(bottom)*1.17,1));ax.set_title(title,loc='left',fontsize=10,fontweight='bold')
            ax.set_ylabel('PJ/year');_axes(ax)
        fig.legend(handles=[Patch(facecolor=palette[g],edgecolor='#747b82',lw=.3,label=labels[g]) for g in palette],
                   loc='lower center',bbox_to_anchor=(.53,.005),ncol=3,frameon=False,fontsize=9)
        fig.subplots_adjust(left=.09,right=.98,top=.86,bottom=.23,wspace=.3)
        _finish(fig,directory,name)

def emissions(sectors,caps,scenarios,years,directory,name):
    groups=['Industry','Power','Transportation'];palette=['#4e79a7','#f28e2b','#b65768']
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(1,3,figsize=(7.8,3.8),sharey=True)
        for ax,s in zip(axes,scenarios):
            frame=sectors.loc[s].reindex(index=years,columns=groups,fill_value=0);bottom=np.zeros(len(years))
            for group,color in zip(groups,palette):
                ax.bar(years,frame[group],bottom=bottom,width=2.5,color=color,edgecolor='white',lw=.25)
                bottom+=frame[group].to_numpy()
            if s!='BAU':ax.plot(years,caps.loc[s].reindex(years).where(lambda v: v<9999),color='#333333',ls='--',lw=1.1,marker='.',ms=3,zorder=4)
            ax.plot(2050,bottom[-1],'o',color='#222222',ms=3,zorder=5)
            ax.text(2050,bottom[-1]+1.0,f'{bottom[-1]:.1f}',ha='center',fontsize=9)
            ax.set_ylim(0,35);ax.set_title(s,fontweight='bold');_axes(ax)
            ax.set_xticks([years[0],2030,2040,years[-1]],[years[0],2030,2040,years[-1]],rotation=55,ha='right')
        axes[0].set_ylabel('Mt CO₂/year')
        handles=[Patch(facecolor=c,label=l) for c,l in zip(palette,['Industry','Power','Transport'])]
        handles+=[Line2D([0],[0],color='#333333',ls='--',label='Scenario cap (ID, NZ)')]
        fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.54,.005),ncol=2,frameon=False,fontsize=8.8)
        fig.subplots_adjust(left=.11,right=.98,top=.87,bottom=.33,wspace=.12)
        _finish(fig,directory,name)

def costs(objectives,investment,scenarios,directory,name):
    order=['Power','Industry','Transformation','Storages','Resources']
    palette={'Power':'#4e79a7','Industry':'#718b35','Transformation':'#8c6bb1','Storages':'#c487a3','Resources':'#b7b7b7'}
    labels={'Power':'Power generation','Industry':'Industry','Transformation':'Fuel conversion','Storages':'Storage power','Resources':'Resources'}
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(1,2,figsize=(7.8,3.65))
        values=objectives.reindex(scenarios)/1000
        axes[0].bar(scenarios,values,color=[SCENARIO_COLORS[s] for s in scenarios],width=.6)
        for i,v in enumerate(values):axes[0].text(i,v+2,f'{v:.2f}',ha='center',fontsize=9)
        axes[0].set_ylim(0,values.max()*1.18);axes[0].set_title('a  Discounted system cost',loc='left',fontsize=10,fontweight='bold')
        bottom=np.zeros(3)
        for group in order:
            v=investment.reindex(index=scenarios,columns=order,fill_value=0)[group]/1000
            axes[1].bar(scenarios,v,bottom=bottom,color=palette[group],width=.6,edgecolor='white',lw=.25);bottom+=v.to_numpy()
        for i,v in enumerate(bottom):axes[1].text(i,v+.5,f'{v:.2f}',ha='center',fontsize=9)
        axes[1].set_ylim(0,max(bottom)*1.18);axes[1].set_title('b  Gross investment outside transport',loc='left',fontsize=9.5,fontweight='bold')
        for ax in axes:ax.set_ylabel(r'Billion EUR$_{2018}$');_axes(ax)
        fig.legend(handles=[Patch(facecolor=palette[g],label=labels[g]) for g in order],loc='lower center',
                   bbox_to_anchor=(.54,.005),ncol=3,frameon=False,fontsize=8.7,handlelength=1.1)
        fig.subplots_adjust(left=.09,right=.98,top=.86,bottom=.29,wspace=.32)
        _finish(fig,directory,name)

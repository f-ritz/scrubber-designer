using ScrubberDesigner.Domain.Calculations;
using ScrubberDesigner.Domain.Services;
namespace ScrubberDesigner.Tests;
public class References {
 [Fact] public void Wankat12D19()=>Assert.InRange(Kremser.NStagesAbsorber(1.26,.0001,.00001,0,105.6),4.45,4.55);
 [Fact] public void Wankat12_2()=>Assert.InRange(Kremser.RecoveryStripper(1.414*1.43,6,.001,0,1.414).XOut,7.44e-6,7.46e-6);
 [Fact] public void VanNess132(){
 var t=new CalculationService().Thermo;
 Assert.Equal(1670d,t.EquilibriumSlope("CO2","H2O",298.15,1e5),6);
 Assert.Equal(550d,t.EquilibriumSlope("H2S","H2O",298.15,1e5),6);
 Assert.Throws<InvalidOperationException>(()=>t.EquilibriumSlope("SO2","MEA",298.15,1e5));}
 [Fact] public void Pinch()=>Assert.Throws<InvalidOperationException>(()=>Kremser.NStagesAbsorber(1.5,.02,.004,.005,1));
 [Fact] public void EqualHeight(){
 var r=NtuHtu.Absorber(100,200,.01,0,1,"design",.95);
 Assert.Equal(r.PackingHeightM!.Value,(r.HtuOlM*r.NtuOl)!.Value,8);}
}

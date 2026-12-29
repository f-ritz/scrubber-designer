using ScrubberDesigner.Domain.Calculations;
namespace ScrubberDesigner.Tests;
public class CircuitTests {
 [Fact] public void RecycleCloses(){
 var c=Circuit.Solve(1000,.1,133000,0,5,Contact.Inverse("",105.6),2600,5,105.6);
 Assert.True(c.Rich>c.Lean&&c.Lean>0&&c.Iterations>1);
 Assert.InRange(Math.Abs(c.Error),0,1e-7);
 Assert.Equal(c.Rich-c.Lean,c.Absorber.Recovery*.1,7);}
 [Fact] public void OneStage(){
 var a=Contact.Rate(100,99,.01,0,1,Contact.Inverse("",1),false);
 Assert.Equal(.5,a.Recovery,9);}
 [Fact] public void OutsideData(){
 Assert.Throws<InvalidOperationException>(()=>Contact.Rate(100,99,.1,0,1,Contact.Inverse("0,0;0.001,0.001",1),false));}
}

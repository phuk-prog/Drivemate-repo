package com.drivemate.app;
public final class AccessibilityPolicyHostTest {
    public static void main(String[] args){
        check(AccessibilityPolicy.columns(330,1,6)==3);
        check(AccessibilityPolicy.columns(330,2,6)==1);
        check(AccessibilityPolicy.columns(600,2,6)==3);
        check(AccessibilityPolicy.columns(330,1,2)==2);
        check(AccessibilityPolicy.columns(0,1,0)==1);
        check(AccessibilityPolicy.columns(40,Float.NaN,6)==1);
        check(AccessibilityPolicy.targetFits(48,48));
        check(!AccessibilityPolicy.targetFits(40,48));
        check(!AccessibilityPolicy.targetFits(48,45));
        check(!AccessibilityPolicy.targetFits(Double.NaN,48));
        System.out.println("PASS 10 accessibility sizing/reflow assertions");
    }
    private static void check(boolean value){if(!value)throw new AssertionError("Accessibility layout policy");}
}

package juliet.bench.cases;
import juliet.bench.BenchMocks;

import testcasesupport.*;

import java.io.*;
import javax.servlet.http.*;


public class Case_046 
{
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        Case_046_base baseObject = new Case_046_impl2();
        baseObject.action(data , request, response);
    }

    




    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = "foo";

        Case_046_base baseObject = new Case_046_impl1();
        baseObject.action(data , request, response);
    }

    




    





}

/* JS Document */

/******************************

[Table of Contents]

1. Vars and Inits
2. Set Header
3. Init Menu
4. Init Quantity


******************************/

$(document).ready(function()
{
	"use strict";

	/* 

	1. Vars and Inits

	*/

	var header = $('.header');
	var menuActive = false;
	var menu = $('.menu');
	var burger = $('.burger_container');

	setHeader();

	$(window).on('resize', function()
	{
		setHeader();
	});

	$(document).on('scroll', function()
	{
		setHeader();
	});

	initMenu();
	initQuantity();

	/* 

	2. Set Header

	*/

	function setHeader()
	{
		if($(window).scrollTop() > 100)
		{
			header.addClass('scrolled');
		}
		else
		{
			header.removeClass('scrolled');
		}
	}

	/* 

	3. Init Menu

	*/

	function initMenu()
	{
		if($('.menu').length)
		{
			var menu = $('.menu');
			if($('.burger_container').length)
			{
				burger.on('click', function()
				{
					if(menuActive)
					{
						closeMenu();
					}
					else
					{
						openMenu();

						$(document).one('click', function cls(e)
						{
							if($(e.target).hasClass('menu_mm'))
							{
								$(document).one('click', cls);
							}
							else
							{
								closeMenu();
							}
						});
					}
				});
			}
		}
	}

	function openMenu()
	{
		menu.addClass('active');
		menuActive = true;
	}

	function closeMenu()
	{
		menu.removeClass('active');
		menuActive = false;
	}

	/* 

	4. Init Quantity

	*/

	function initQuantity()
	{
		if(!$('._unused_never').length && $('.product_quantity').length)
		{
			$('.product_quantity').each(function()
			{
				var quantity = $(this);
				var input = quantity.find('.quantity_input');
				var incButton = quantity.find('.quantity_inc');
				var decButton = quantity.find('.quantity_dec');

				incButton.on('click', function()
				{
					var currentValue = parseInt(input.val(), 10);
					if(isNaN(currentValue) || currentValue < 1)
					{
						currentValue = 1;
					}
					input.val(currentValue + 1);
				});

				decButton.on('click', function()
				{
					var currentValue = parseInt(input.val(), 10);
					if(isNaN(currentValue) || currentValue <= 1)
					{
						input.val(1);
						return;
					}
					input.val(currentValue - 1);
				});

				input.on('input', function()
				{
					var cleaned = input.val().replace(/[^0-9]/g, '');
					input.val(cleaned);
				});

				input.on('blur', function()
				{
					var currentValue = parseInt(input.val(), 10);
					if(isNaN(currentValue) || currentValue < 1)
					{
						input.val(1);
					}
				});
			});
		}
	}
});
